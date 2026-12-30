import pathlib
import re
import sys
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import export_obsidian as eo  # noqa: E402


class TestHelpers(unittest.TestCase):
    def test_normalize_obsidian_tag(self):
        self.assertEqual(eo.normalize_obsidian_tag("Computer Sciences"), "computer-sciences")
        self.assertEqual(eo.normalize_obsidian_tag("Vue.js"), "vue-js")
        self.assertEqual(eo.normalize_obsidian_tag("3D Printing"), "3d-printing")
        self.assertEqual(eo.normalize_obsidian_tag("Tools & Experiments"), "tools-and-experiments")
        self.assertEqual(eo.normalize_obsidian_tag("#Deep Learning"), "deep-learning")
        self.assertEqual(eo.normalize_obsidian_tag("2025"), "tag-2025")

    def test_yaml_frontmatter_quoting_and_types(self):
        fm = eo.dump_yaml_frontmatter(
            {
                "title": "GLO-2003: Testing & Refactoring",
                "date": "2025-09-06",
                "draft": True,
                "year": 2024,
                "banner": "[[attachments/demo/cover.png]]",
                "tags": ["computer-sciences", "vue-js"],
            }
        )
        self.assertIn('title: "GLO-2003: Testing & Refactoring"', fm)
        self.assertIn("date: 2025-09-06", fm)
        self.assertIn("draft: true", fm)
        self.assertIn("year: 2024", fm)
        self.assertIn('banner: "[[attachments/demo/cover.png]]"', fm)
        self.assertIn("tags:\n  - computer-sciences\n  - vue-js", fm)

    def test_code_fence_normalization_and_raw_stripping(self):
        block = "```c++ linenos\n{% raw %}\nint x = 1;\n{% endraw %}\n```\n"
        cleaned = eo.clean_code_fence(block)
        self.assertEqual(cleaned, "```cpp\nint x = 1;\n```\n")

    def test_math_macro_expansion(self):
        macros = eo.load_math_macros(REPO_ROOT)
        self.assertIn("\\SO", macros)
        self.assertIn("\\vect", macros)
        self.assertIn("\\inner", macros)

        text = r"Group $\SO(2)$ with $\vect{x}$ and $\inner{u}{v}$ plus $$\dv{y}{x} = \so(2)$$"
        expanded = eo.expand_math_macros(text, macros)
        self.assertIn(r"$\mathrm{SO}(2)$", expanded)
        self.assertIn(r"$\boldsymbol{x}$", expanded)
        self.assertIn(r"$\left\langleu,v\right\rangle$".replace(r"\left\langleu", r"\left\langle u").replace(" u", "u"), expanded)
        self.assertIn(r"\frac{\mathrm{d} y}{\mathrm{d} x} = \mathfrak{so}(2)", expanded)

    def test_html_table_conversion(self):
        html_tbl = (
            "<table><thead><tr><th>A</th><th>B</th></tr></thead>"
            '<tbody><tr><td style="background-color:red;"><i>$p_1$</i></td><td><i>$p_2$</i></td></tr></tbody></table>'
        )
        md = eo.convert_html_table_to_markdown(html_tbl)
        self.assertIn("| A | B |", md)
        self.assertIn('<span style="color:red">*$p_1$*</span>', md)
        self.assertIn("| *$p_2$* |", md)


class TestFullSiteExport(unittest.TestCase):
    def test_export_real_site_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            exporter = eo.ObsidianExporter(
                repo_root=REPO_ROOT,
                content_dir=REPO_ROOT / "content",
                output_dir=out_dir,
                include_drafts=False,
                clean=True,
            )
            stats = exporter.export()
            self.assertGreater(stats.notes_written, 100)
            self.assertEqual(stats.warnings, [])

            # Check directory layout matches expectations
            self.assertTrue((out_dir / "blog").is_dir())
            self.assertTrue((out_dir / "creative").is_dir())
            self.assertTrue((out_dir / "projects").is_dir())
            self.assertTrue((out_dir / "attachments").is_dir())
            self.assertTrue((out_dir / "Papers.md").is_file())

            # Check Papers.md structure and patent label
            papers_md = (out_dir / "Papers.md").read_text(encoding="utf-8")
            self.assertIn("## Research Papers", papers_md)
            self.assertIn("## Contributed Work", papers_md)
            self.assertIn("## Patents", papers_md)
            self.assertIn("[Patent](https://patents.google.com/patent/US11521357B2/en)", papers_md)
            self.assertIn("[[blog/2023-07-11-maskbev|Blog post: MaskBEV]]", papers_md)

            # Validate every exported note
            for note_path in out_dir.rglob("*.md"):
                text = note_path.read_text(encoding="utf-8")
                m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
                self.assertIsNotNone(m, f"Missing YAML frontmatter in {note_path}")
                fm_text, body = m.group(1), m.group(2)

                # Verify no leftover Zola shortcodes anywhere
                self.assertIsNone(
                    re.search(r"\{%\s*<|\{\{\s*<|\{%\s*(?:raw|endraw)\s*%\}", body),
                    f"Leftover shortcode in {note_path}",
                )

                # Verify outside code blocks: no @/ links, no raw HTML tags, all wikilinks resolve
                non_code = "".join(chunk for is_code, chunk in eo.split_code_fences(body) if not is_code)
                non_code_no_inline = re.sub(r"`+[^`]*?`+", "", non_code)

                self.assertNotIn("@/", non_code_no_inline, f"Leftover Zola link in {note_path}")
                self.assertIsNone(
                    re.search(r"<(a|img|details|summary|div|table|figure|figcaption)\b", non_code_no_inline, re.I),
                    f"Leftover HTML tag in {note_path}",
                )

                for wl in re.finditer(r"(!?)\[\[([^\]]+)\]\]", fm_text + "\n" + non_code_no_inline):
                    target = wl.group(2).split("|", 1)[0].split("#", 1)[0].strip()
                    if not target:
                        continue
                    if target.startswith("attachments/"):
                        self.assertTrue((out_dir / target).exists(), f"Broken attachment {target} in {note_path}")
                    else:
                        self.assertTrue((out_dir / f"{target}.md").exists(), f"Broken wikilink {target} in {note_path}")

    def test_export_includes_drafts_and_expands_pyodide_and_math(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp)
            exporter = eo.ObsidianExporter(
                repo_root=REPO_ROOT,
                content_dir=REPO_ROOT / "content",
                output_dir=out_dir,
                include_drafts=True,
                clean=True,
            )
            stats = exporter.export()
            self.assertEqual(stats.warnings, [])
            lie_note = out_dir / "blog" / "2026-11-02-lie-algebra.md"
            self.assertTrue(lie_note.exists())
            text = lie_note.read_text(encoding="utf-8")
            self.assertIn("draft: true", text)
            self.assertIn("> [!example]- SO(2) Robot Heading and Sensor Point Setup", text)
            self.assertIn("def so2_figure(", text)
            self.assertIn(r"\mathrm{SO}(2)", text)
            self.assertIn(r"\mathfrak{so}(2)", text)
            self.assertNotIn(r"\SO(", text)


if __name__ == "__main__":
    unittest.main()
