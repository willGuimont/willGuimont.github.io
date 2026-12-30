#!/usr/bin/env python3
"""Export Zola site content (blog, creative, projects, papers) to an Obsidian vault."""

from __future__ import annotations

import argparse
import datetime
import html
import pathlib
import re
import shutil
import sys
import tomllib
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import unquote, urlparse

# Theme demo posts in content/blog/ that are not authored articles.
THEME_DEMO_SLUGS = {"quill-demo", "quill-demo-2"}

# Code fence language normalization for Obsidian (CodeMirror / Prism).
CODE_LANG_MAP = {
    "c++": "cpp",
    "dockerfile": "dockerfile",
    "common-lisp": "lisp",
    "cmd": "batch",
    "sh": "bash",
}

# Duckquill alert types -> Obsidian built-in callout types.
ALERT_TYPE_MAP = {
    "note": "note",
    "tip": "tip",
    "important": "important",
    "warning": "warning",
    "caution": "caution",
    "edit": "info",
    "fact": "info",
}

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".avif"}
DATE_PREFIX_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)$")
FRONTMATTER_RE = re.compile(r"^\+\+\+[ \t]*\r?\n(.*?)\r?\n\+\+\+[ \t]*(?:\r?\n)?(.*)$", re.S)


@dataclass
class PageMeta:
    section: str  # "blog", "creative", "projects", "papers"
    source_path: pathlib.Path
    rel_content_path: str  # e.g. "blog/2025-09-06-bash-workshop/index.md"
    slug: str  # e.g. "2025-09-06-bash-workshop" or "cancontrol"
    note_rel_path: str  # e.g. "blog/2025-09-06-bash-workshop.md" or "Papers.md"
    note_target: str  # wikilink target without .md, e.g. "blog/2025-09-06-bash-workshop"
    title: str
    url_path: str  # e.g. "/blog/bash-workshop/"
    frontmatter: dict[str, Any]
    body: str
    draft: bool = False


@dataclass
class ExportStats:
    notes_written: int = 0
    attachments_copied: int = 0
    skipped_drafts: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# YAML serialization (Obsidian Properties compatible, stdlib-only)
# ---------------------------------------------------------------------------

YAML_RESERVED = {
    "true",
    "false",
    "yes",
    "no",
    "on",
    "off",
    "null",
    "~",
    "y",
    "n",
}


def format_yaml_scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime.datetime):
        return value.date().isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, (int, float)):
        return str(value)

    text = str(value)
    if text == "":
        return '""'

    # Keep ISO dates unquoted if passed as string matching YYYY-MM-DD
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return text

    needs_quote = (
        text.lower() in YAML_RESERVED
        or text[0] in "-?:,[]{}#&*!|>'\"%@`"
        or text[-1] in ": "
        or text[0] == " "
        or any(ch in text for ch in (": ", " #", "\n", "\r", "\t", '"', "[", "]", "{", "}"))
        or re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?", text) is not None
    )
    if not needs_quote:
        return text

    escaped = (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return f'"{escaped}"'


def dump_yaml_frontmatter(props: dict[str, Any]) -> str:
    lines = ["---"]
    for key, value in props.items():
        if value is None:
            continue
        if isinstance(value, list):
            if not value:
                continue
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"  - {format_yaml_scalar(item)}")
        else:
            lines.append(f"{key}: {format_yaml_scalar(value)}")
    lines.append("---")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Tag & wikilink helpers
# ---------------------------------------------------------------------------


def normalize_obsidian_tag(raw: str) -> str:
    """Convert a Zola tag/category into a valid Obsidian tag (no spaces or dots)."""
    tag = raw.strip().lstrip("#")
    tag = tag.replace("&", "and")
    tag = re.sub(r"\.+", "-", tag)
    tag = re.sub(r"[^a-zA-Z0-9_\-/]+", "-", tag)
    tag = re.sub(r"-{2,}", "-", tag).strip("-/")
    tag = tag.lower()
    if not tag:
        return ""
    # Obsidian tags must contain at least one non-numeric character
    if tag.isdigit():
        tag = f"tag-{tag}"
    return tag


def make_wikilink(target: str, alias: str | None = None, *, embed: bool = False) -> str:
    prefix = "!" if embed else ""
    if alias:
        clean_alias = alias.replace("|", "\\|").replace("]", "").strip()
        # For image embeds, a purely numeric alias sets width in Obsidian; omit it.
        if embed and re.fullmatch(r"\d+(?:x\d+)?", clean_alias):
            clean_alias = ""
        if clean_alias and clean_alias != target and clean_alias != pathlib.PurePosixPath(target).name:
            return f"{prefix}[[{target}|{clean_alias}]]"
    return f"{prefix}[[{target}]]"


def parse_toml_markdown(path: pathlib.Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    fm = tomllib.loads(match.group(1))
    body = match.group(2)
    return fm, body


def derive_zola_url_path(section: str, slug: str) -> str:
    if section == "papers":
        return "/papers/"
    if section in ("blog", "creative"):
        m = DATE_PREFIX_RE.match(slug)
        url_slug = m.group(2) if m else slug
        return f"/{section}/{url_slug}/"
    return f"/{section}/{slug}/"


def load_base_url(repo_root: pathlib.Path) -> str:
    config_path = repo_root / "config.toml"
    if config_path.exists():
        cfg = tomllib.loads(config_path.read_text(encoding="utf-8"))
        base_url = cfg.get("base_url")
        if isinstance(base_url, str) and base_url:
            return base_url.rstrip("/")
    return "https://willguimont.com"


# ---------------------------------------------------------------------------
# KaTeX prelude macro loader & expander (for Obsidian MathJax compatibility)
# ---------------------------------------------------------------------------


def load_math_macros(repo_root: pathlib.Path) -> dict[str, str]:
    prelude_path = repo_root / "static" / "math-prelude.js"
    if not prelude_path.exists():
        return {}
    text = prelude_path.read_text(encoding="utf-8")
    macros: dict[str, str] = {}
    for m in re.finditer(r'"(\\\\[a-zA-Z]+)"\s*:\s*"((?:[^"\\]|\\.)*)"', text):
        name = m.group(1).replace("\\\\", "\\")
        expansion = m.group(2).replace("\\\\", "\\").replace('\\"', '"')
        macros[name] = expansion
    return macros


def _read_tex_arg(src: str, pos: int) -> tuple[str | None, int]:
    n = len(src)
    while pos < n and src[pos].isspace():
        pos += 1
    if pos >= n:
        return None, pos
    if src[pos] == "{":
        depth = 0
        start = pos + 1
        i = pos
        while i < n:
            ch = src[i]
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return src[start:i], i + 1
            i += 1
        return None, pos
    # Single control sequence or single character argument
    if src[pos] == "\\":
        m = re.match(r"\\[a-zA-Z]+|\\.", src[pos:])
        if m:
            return m.group(0), pos + len(m.group(0))
    return src[pos], pos + 1


def expand_math_macros_in_expr(expr: str, macros: dict[str, str]) -> str:
    if not macros or "\\" not in expr:
        return expr

    out: list[str] = []
    i = 0
    n = len(expr)
    while i < n:
        if expr[i] == "\\":
            m = re.match(r"\\[a-zA-Z]+", expr[i:])
            if m and m.group(0) in macros:
                cmd = m.group(0)
                template = macros[cmd]
                end_pos = i + len(cmd)
                arg_nums = [int(x) for x in re.findall(r"#(\d+)", template)]
                num_args = max(arg_nums) if arg_nums else 0
                if num_args == 0:
                    out.append(template)
                    i = end_pos
                    continue
                args: list[str] = []
                cur = end_pos
                ok = True
                for _ in range(num_args):
                    arg, cur = _read_tex_arg(expr, cur)
                    if arg is None:
                        ok = False
                        break
                    args.append(expand_math_macros_in_expr(arg, macros))
                if ok:
                    expanded = template
                    for idx, val in enumerate(args, 1):
                        expanded = expanded.replace(f"#{idx}", val)
                    out.append(expanded)
                    i = cur
                    continue
        out.append(expr[i])
        i += 1
    return "".join(out)


def expand_math_macros(text: str, macros: dict[str, str]) -> str:
    if not macros or "$" not in text:
        return text

    # Display math $$...$$ first, then inline $...$
    def _replace_display(m: re.Match[str]) -> str:
        return f"$${expand_math_macros_in_expr(m.group(1), macros)}$$"

    def _replace_inline(m: re.Match[str]) -> str:
        return f"${expand_math_macros_in_expr(m.group(1), macros)}$"

    text = re.sub(r"\$\$(.*?)\$\$", _replace_display, text, flags=re.S)
    text = re.sub(r"(?<!\\)(?<!\$)\$(?!\$)([^$\n]+?)(?<!\\)\$(?!\$)", _replace_inline, text)
    return text


# ---------------------------------------------------------------------------
# Code fence normalization & protection
# ---------------------------------------------------------------------------

FENCE_START_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,})([^\n]*)$")


def normalize_fence_info(info: str) -> str:
    stripped = info.strip()
    if not stripped:
        return ""
    # Strip Zola highlighting options like linenos, hl_lines=..., linenostart=..., hide_lines=...
    tokens = stripped.split()
    lang = tokens[0].split(",")[0].strip()
    lang_lower = lang.lower()
    return CODE_LANG_MAP.get(lang_lower, lang)


def split_code_fences(text: str) -> list[tuple[bool, str]]:
    """Split markdown into (is_code_fence, chunk) segments."""
    segments: list[tuple[bool, str]] = []
    lines = text.splitlines(keepends=True)
    buf: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in lines:
        if not in_fence:
            m = FENCE_START_RE.match(line.rstrip("\r\n"))
            if m:
                if buf:
                    segments.append((False, "".join(buf)))
                    buf = []
                in_fence = True
                fence_char = m.group(2)[0]
                fence_len = len(m.group(2))
                buf.append(line)
            else:
                buf.append(line)
        else:
            buf.append(line)
            stripped = line.strip()
            if (
                len(stripped) >= fence_len
                and set(stripped) == {fence_char}
            ):
                segments.append((True, "".join(buf)))
                buf = []
                in_fence = False

    if buf:
        segments.append((in_fence, "".join(buf)))
    return segments


def clean_code_fence(block: str) -> str:
    lines = block.splitlines(keepends=True)
    if not lines:
        return block

    # Normalize opening fence language
    m = FENCE_START_RE.match(lines[0].rstrip("\r\n"))
    if m:
        indent, fence, info = m.group(1), m.group(2), m.group(3)
        norm_lang = normalize_fence_info(info)
        eol = "\n" if lines[0].endswith("\n") else ""
        lines[0] = f"{indent}{fence}{norm_lang}{eol}"

    # Strip Tera {% raw %} / {% endraw %} lines inside code blocks
    cleaned: list[str] = [lines[0]]
    for line in lines[1:-1]:
        if re.fullmatch(r"[ \t]*\{%-?\s*(?:raw|endraw)\s*-?%\}[ \t]*\r?\n?", line):
            continue
        cleaned.append(line)
    if len(lines) > 1:
        cleaned.append(lines[-1])
    return "".join(cleaned)


def transform_outside_inline_code(text: str, fn) -> str:
    """Apply fn(segment) only outside inline backtick spans."""
    # Match inline code spans (`...`, ``...``, etc.)
    parts = re.split(r"(`+[^`]*?`+)", text)
    for idx in range(0, len(parts), 2):
        parts[idx] = fn(parts[idx])
    return "".join(parts)


# ---------------------------------------------------------------------------
# HTML table -> Markdown table helper
# ---------------------------------------------------------------------------


def convert_html_table_to_markdown(table_html: str) -> str:
    """Convert simple HTML <table> blocks to Obsidian-friendly Markdown tables."""
    rows: list[tuple[bool, list[str]]] = []
    for tr_m in re.finditer(r"<tr\b[^>]*>(.*?)</tr>", table_html, re.S | re.I):
        tr_inner = tr_m.group(1)
        cells: list[str] = []
        is_header = False
        for cell_m in re.finditer(r"<(th|td)\b([^>]*)>(.*?)</\1>", tr_inner, re.S | re.I):
            tag = cell_m.group(1).lower()
            attrs = cell_m.group(2)
            inner = cell_m.group(3).strip()
            if tag == "th":
                is_header = True
            # Convert simple <i>...</i> or <b>...</b> inside cell
            inner = re.sub(r"<i\b[^>]*>(.*?)</i>", r"*\1*", inner, flags=re.S | re.I)
            inner = re.sub(r"<(b|strong)\b[^>]*>(.*?)</\1>", r"**\2**", inner, flags=re.S | re.I)
            # Collapse internal whitespace/newlines for Markdown table cell safety
            inner = re.sub(r"\s+", " ", inner).strip()
            # Preserve red background/color highlight semantically using inline span
            style_m = re.search(r'style=["\']([^"\']+)["\']', attrs, re.I)
            if style_m:
                style = style_m.group(1)
                bg_m = re.search(r"background-color\s*:\s*([^;]+)", style, re.I)
                if bg_m:
                    color = bg_m.group(1).strip()
                    inner = f'<span style="color:{color}">{inner}</span>'
            cells.append(inner)
        if cells:
            rows.append((is_header, cells))

    if not rows:
        return table_html

    col_count = max(len(r[1]) for r in rows)
    md_lines: list[str] = []
    header_cells = rows[0][1] + [""] * (col_count - len(rows[0][1]))
    md_lines.append("| " + " | ".join(header_cells) + " |")
    md_lines.append("| " + " | ".join(["---"] * col_count) + " |")
    for _, cells in rows[1:]:
        padded = cells + [""] * (col_count - len(cells))
        md_lines.append("| " + " | ".join(padded) + " |")
    return "\n".join(md_lines)


def format_callout(callout_type: str, body: str, title: str = "", *, collapsible: str = "") -> str:
    """Format an Obsidian callout block (> [!type] Title)."""
    header = f"> [!{callout_type}]{collapsible}"
    if title:
        header += f" {title}"

    body_stripped = body.strip("\n")
    if not body_stripped:
        return header

    quoted_lines = [header]
    for line in body_stripped.splitlines():
        if line.strip() == "":
            quoted_lines.append(">")
        else:
            quoted_lines.append(f"> {line}")
    return "\n".join(quoted_lines)


# ---------------------------------------------------------------------------
# Main exporter class
# ---------------------------------------------------------------------------


class ObsidianExporter:
    def __init__(
        self,
        repo_root: pathlib.Path,
        content_dir: pathlib.Path,
        output_dir: pathlib.Path,
        *,
        base_url: str | None = None,
        include_drafts: bool = False,
        include_demos: bool = False,
        clean: bool = False,
        dry_run: bool = False,
    ) -> None:
        self.repo_root = repo_root.resolve()
        self.content_dir = content_dir.resolve()
        self.output_dir = output_dir.resolve()
        self.base_url = (base_url or load_base_url(self.repo_root)).rstrip("/")
        self.base_host = urlparse(self.base_url).netloc.lower()
        self.include_drafts = include_drafts
        self.include_demos = include_demos
        self.clean = clean
        self.dry_run = dry_run

        self.math_macros = load_math_macros(self.repo_root)
        self.pages_by_content_path: dict[str, PageMeta] = {}
        self.pages_by_url_path: dict[str, PageMeta] = {}
        self.all_pages: list[PageMeta] = []
        self._copied_attachments: set[str] = set()
        self.stats = ExportStats()

    # ---- Discovery ----

    def discover(self) -> None:
        for section in ("blog", "creative", "projects"):
            sec_dir = self.content_dir / section
            if not sec_dir.exists():
                continue
            for md_path in sorted(sec_dir.rglob("*.md")):
                if md_path.name == "_index.md":
                    continue
                fm, body = parse_toml_markdown(md_path)
                rel_to_sec = md_path.relative_to(sec_dir)
                slug = rel_to_sec.parent.name if md_path.name == "index.md" else md_path.stem
                if section == "blog" and slug in THEME_DEMO_SLUGS and not self.include_demos:
                    self.stats.skipped_drafts.append(f"{section}/{slug}")
                    continue
                is_draft = bool(fm.get("draft", False))
                if is_draft and not self.include_drafts:
                    self.stats.skipped_drafts.append(f"{section}/{slug}")
                    continue

                rel_content = md_path.relative_to(self.content_dir).as_posix()
                note_target = f"{section}/{slug}"
                note_rel_path = f"{note_target}.md"
                url_path = derive_zola_url_path(section, slug)
                title = str(fm.get("title") or slug)

                page = PageMeta(
                    section=section,
                    source_path=md_path,
                    rel_content_path=rel_content,
                    slug=slug,
                    note_rel_path=note_rel_path,
                    note_target=note_target,
                    title=title,
                    url_path=url_path,
                    frontmatter=fm,
                    body=body,
                    draft=is_draft,
                )
                self._register_page(page)

        papers_path = self.content_dir / "papers" / "index.md"
        if papers_path.exists():
            fm, body = parse_toml_markdown(papers_path)
            page = PageMeta(
                section="papers",
                source_path=papers_path,
                rel_content_path="papers/index.md",
                slug="papers",
                note_rel_path="Papers.md",
                note_target="Papers",
                title=str(fm.get("title") or "Papers"),
                url_path="/papers/",
                frontmatter=fm,
                body=body,
                draft=False,
            )
            self._register_page(page)

    def _register_page(self, page: PageMeta) -> None:
        self.all_pages.append(page)
        self.pages_by_content_path[page.rel_content_path] = page
        # Also allow lookup without leading/trailing slashes
        self.pages_by_url_path[page.url_path.rstrip("/")] = page

    # ---- Link & Asset Resolution ----

    def resolve_zola_target(self, raw_path: str) -> tuple[PageMeta | None, str]:
        """Resolve a Zola content path like '@/blog/2019-01-27-abstract-data-type/index.md#frag'."""
        path_str = raw_path
        if path_str.startswith("@/"):
            path_str = path_str[2:]
        path_str = path_str.lstrip("/")
        fragment = ""
        if "#" in path_str:
            path_str, fragment = path_str.split("#", 1)
        page = self.pages_by_content_path.get(path_str)
        if page is None and not path_str.endswith(".md"):
            page = self.pages_by_content_path.get(f"{path_str.rstrip('/')}/index.md")
        return page, fragment

    def resolve_self_url(self, url: str) -> tuple[PageMeta | None, str]:
        parsed = urlparse(url)
        if parsed.netloc.lower() != self.base_host:
            return None, ""
        norm_path = parsed.path.rstrip("/")
        page = self.pages_by_url_path.get(norm_path)
        return page, parsed.fragment

    def register_attachment(self, page: PageMeta, rel_asset: str) -> str | None:
        """Copy a colocated asset into attachments/<slug>/ and return its vault-relative path."""
        decoded = unquote(rel_asset).split("#", 1)[0].split("?", 1)[0]
        src_file = (page.source_path.parent / decoded).resolve()
        if not src_file.exists() or not src_file.is_file():
            self.stats.warnings.append(f"Missing asset {rel_asset!r} referenced in {page.rel_content_path}")
            return None

        # Preserve relative subpath if inside a subdirectory of the page bundle
        try:
            rel_in_bundle = src_file.relative_to(page.source_path.parent.resolve()).as_posix()
        except ValueError:
            rel_in_bundle = src_file.name

        dest_rel = f"attachments/{page.slug}/{rel_in_bundle}"
        if dest_rel not in self._copied_attachments:
            dest_abs = self.output_dir / dest_rel
            if not self.dry_run:
                dest_abs.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest_abs)
            self._copied_attachments.add(dest_rel)
            self.stats.attachments_copied += 1
        return dest_rel

    def _convert_link_target(
        self,
        page: PageMeta,
        target: str,
        label: str,
        *,
        is_image: bool,
    ) -> str:
        target = target.strip()

        # 1. Zola internal link @/...
        if target.startswith("@/"):
            target_page, fragment = self.resolve_zola_target(target)
            if target_page is not None:
                wl_target = f"{target_page.note_target}#{fragment}" if fragment else target_page.note_target
                return make_wikilink(wl_target, label or target_page.title, embed=False)
            self.stats.warnings.append(f"Unresolved Zola link {target!r} in {page.rel_content_path}")
            return f"[{label}]({target})"

        # 2. Pure fragment anchor
        if target.startswith("#"):
            return f"[[{target}|{label}]]" if label else f"[[{target}]]"

        # 3. External URL (check if it points to an exported page on our own site)
        if re.match(r"^(?:https?:|mailto:)", target, re.I):
            if not is_image:
                target_page, fragment = self.resolve_self_url(target)
                if target_page is not None:
                    wl_target = f"{target_page.note_target}#{fragment}" if fragment else target_page.note_target
                    return make_wikilink(wl_target, label or target_page.title, embed=False)
            prefix = "!" if is_image else ""
            return f"{prefix}[{label}]({target})"

        # 4. Root-relative path (/...)
        if target.startswith("/"):
            parsed = urlparse(target)
            target_page = self.pages_by_url_path.get(parsed.path.rstrip("/"))
            if target_page is not None and not is_image:
                wl_target = f"{target_page.note_target}#{parsed.fragment}" if parsed.fragment else target_page.note_target
                return make_wikilink(wl_target, label or target_page.title, embed=False)
            full_url = f"{self.base_url}{target}"
            prefix = "!" if is_image else ""
            return f"{prefix}[{label}]({full_url})"

        # 5. Relative colocated asset (image, PDF, PPTX, etc.)
        dest_rel = self.register_attachment(page, target)
        if dest_rel is not None:
            ext = pathlib.PurePosixPath(dest_rel).suffix.lower()
            embed = is_image or ext in IMAGE_EXTENSIONS
            return make_wikilink(dest_rel, label, embed=embed)

        prefix = "!" if is_image else ""
        return f"{prefix}[{label}]({target})"

    # ---- Body conversion ----

    def _convert_pyodide_demo(self, page: PageMeta, attrs_str: str, inner_body: str) -> str:
        attrs = dict(re.findall(r'([a-zA-Z0-9_]+)\s*=\s*"([^"]*)"', attrs_str))
        title = attrs.get("title", "Interactive Python example")
        code_path_attr = attrs.get("code_path", "")
        source_attr = attrs.get("source", "")

        py_file: pathlib.Path | None = None
        if code_path_attr:
            candidate = self.repo_root / code_path_attr
            if candidate.exists():
                py_file = candidate
        if py_file is None and source_attr:
            candidate = self.content_dir / source_attr.lstrip("/")
            if candidate.exists():
                py_file = candidate

        parts: list[str] = []
        intro = self._convert_markdown_chunk(page, inner_body.strip())
        if intro:
            parts.append(intro)

        if py_file is not None:
            code_text = py_file.read_text(encoding="utf-8").rstrip("\n")
            parts.append(f"```python\n{code_text}\n```")
        else:
            self.stats.warnings.append(
                f"Pyodide source not found ({code_path_attr or source_attr!r}) in {page.rel_content_path}"
            )

        return format_callout("example", "\n\n".join(parts), title=title, collapsible="-")

    def _convert_alert(self, page: PageMeta, attrs_str: str, inner_body: str) -> str:
        alert_type = "note"
        for key in ALERT_TYPE_MAP:
            if re.search(rf"\b{key}\s*=\s*\{{?\s*true\s*\}}?", attrs_str, re.I):
                alert_type = ALERT_TYPE_MAP[key]
                break
        converted_inner = self.convert_body(page, inner_body.strip())
        return format_callout(alert_type, converted_inner)

    def _convert_details(self, page: PageMeta, summary: str, inner_body: str) -> str:
        # Remove leading/trailing <br /> tags often placed inside <details> for HTML spacing
        cleaned = re.sub(r"^\s*(?:<br\s*/?>\s*)+", "", inner_body, flags=re.I)
        cleaned = re.sub(r"(?:\s*<br\s*/?>)+\s*$", "", cleaned, flags=re.I)
        converted_inner = self.convert_body(page, cleaned.strip())
        return format_callout("example", converted_inner, title=summary.strip(), collapsible="-")

    def _convert_non_code_markdown(self, page: PageMeta, text: str) -> str:
        """Transform links, images, HTML elements, YouTube embeds, and math outside code."""
        # Strip standalone Tera raw/endraw if any outside code blocks
        text = re.sub(r"^[ \t]*\{%-?\s*(?:raw|endraw)\s*-?%\}[ \t]*\r?\n?", "", text, flags=re.M)

        # YouTube shortcode: {{<youtube id="..." />}}
        def _repl_youtube(m: re.Match[str]) -> str:
            attrs = m.group(1)
            id_m = re.search(r'id\s*=\s*"([^"]+)"', attrs)
            if not id_m:
                return m.group(0)
            vid = id_m.group(1)
            return f"![YouTube](https://www.youtube.com/watch?v={vid})"

        text = re.sub(r"\{\{\s*<youtube\s+([^>]+?)/?>\s*\}\}", _repl_youtube, text)

        # <figure> with <img> and <figcaption>
        def _repl_figure(m: re.Match[str]) -> str:
            inner = m.group(1)
            cap_m = re.search(r"<figcaption\b[^>]*>(.*?)</figcaption>", inner, re.S | re.I)
            caption = cap_m.group(1).strip() if cap_m else ""
            without_cap = re.sub(r"<figcaption\b[^>]*>.*?</figcaption>", "", inner, flags=re.S | re.I).strip()
            converted = self._convert_html_imgs(page, without_cap)
            if caption:
                return f"{converted}\n*{caption}*"
            return converted

        text = re.sub(r"<figure\b[^>]*>(.*?)</figure>", _repl_figure, text, flags=re.S | re.I)

        # Unwrap <div class="img-row">...</div> cleanly as matched pairs
        def _repl_img_row(m: re.Match[str]) -> str:
            inner = m.group(1)
            lines = [ln.strip() for ln in inner.splitlines() if ln.strip()]
            return "\n\n".join(lines)

        text = re.sub(
            r'<div\s+class="img-row"[^>]*>(.*?)</div>',
            _repl_img_row,
            text,
            flags=re.S | re.I,
        )

        # Convert HTML <table> blocks to Markdown tables
        text = re.sub(
            r"<table\b[^>]*>.*?</table>",
            lambda m: convert_html_table_to_markdown(m.group(0)),
            text,
            flags=re.S | re.I,
        )

        # Convert HTML <img ...> tags
        text = self._convert_html_imgs(page, text)

        # Convert HTML <a href="...">text</a> tags
        def _repl_anchor(m: re.Match[str]) -> str:
            attrs = m.group(1)
            inner = html.unescape(m.group(2).strip())
            href_m = re.search(r'href\s*=\s*["\']([^"\']+)["\']', attrs, re.I)
            if not href_m:
                return inner
            href = html.unescape(href_m.group(1))
            return self._convert_link_target(page, href, inner, is_image=False)

        text = re.sub(r"<a\b([^>]*)>(.*?)</a>", _repl_anchor, text, flags=re.S | re.I)

        # Convert Markdown images & links: ![alt](target) and [label](target)
        def _repl_md_link(m: re.Match[str]) -> str:
            is_img = m.group(1) == "!"
            label = m.group(2)
            target = m.group(3)
            # Strip optional Markdown title: url "title"
            title_m = re.match(r'^(\S+)\s+"[^"]*"$', target.strip())
            if title_m:
                target = title_m.group(1)
            return self._convert_link_target(page, target, label, is_image=is_img)

        text = re.sub(r"(!?)\[([^\]]*)\]\(([^)\n]+)\)", _repl_md_link, text)

        # Remove standalone spacing <br /> lines
        text = re.sub(r"^[ \t]*<br\s*/?>[ \t]*\r?\n?", "", text, flags=re.M | re.I)

        # Expand custom KaTeX prelude macros inside math spans
        text = expand_math_macros(text, self.math_macros)

        return text

    def _convert_html_imgs(self, page: PageMeta, text: str) -> str:
        def _repl_img(m: re.Match[str]) -> str:
            attrs = m.group(1)
            src_m = re.search(r'src\s*=\s*["\']([^"\']+)["\']', attrs, re.I)
            if not src_m:
                return m.group(0)
            alt_m = re.search(r'alt\s*=\s*["\']([^"\']*)["\']', attrs, re.I)
            src = html.unescape(src_m.group(1))
            alt = html.unescape(alt_m.group(1)) if alt_m else ""
            return self._convert_link_target(page, src, alt, is_image=True)

        return re.sub(r"<img\b([^>]*)/?>", _repl_img, text, flags=re.I)

    def _convert_markdown_chunk(self, page: PageMeta, chunk: str) -> str:
        """Convert a markdown chunk that has no fenced code blocks (may have inline code)."""
        return transform_outside_inline_code(
            chunk,
            lambda seg: self._convert_non_code_markdown(page, seg),
        )

    def convert_body(self, page: PageMeta, body: str) -> str:
        # 1. Handle block-level shortcodes & <details> first (preserving inner code fences)
        #    We mask top-level fenced code blocks ONLY when searching for outer shortcodes
        #    Wait: alerts/crt/details can wrap code fences, while code fences don't wrap alerts.
        #    Process CRT blocks (including <div class="wide-crt"> wrappers, even if overlapping)
        body = re.sub(
            r'<div\s+class="wide-crt"[^>]*>\s*(.*?)\s*</div>',
            lambda m: m.group(1),
            body,
            flags=re.S | re.I,
        )
        body = re.sub(
            r"\{%\s*<crt>\s*%\}(.*?)\{%\s*</crt>\s*%\}",
            lambda m: m.group(1).strip("\n"),
            body,
            flags=re.S,
        )

        # Replace block shortcodes with unique placeholders so inner conversions happen once
        placeholders: dict[str, str] = {}

        def _stash(rendered: str) -> str:
            token = f"@@OBSIDIAN_BLOCK_{len(placeholders)}@@"
            placeholders[token] = rendered
            return token

        # Pyodide demos
        body = re.sub(
            r"\{%\s*<pyodide_demo\s+([^>]+)>\s*%\}(.*?)\{%\s*</pyodide_demo>\s*%\}",
            lambda m: _stash(self._convert_pyodide_demo(page, m.group(1), m.group(2))),
            body,
            flags=re.S,
        )

        # Duckquill alerts -> Obsidian callouts
        body = re.sub(
            r"\{%\s*<alert\s+([^>]+)>\s*%\}(.*?)\{%\s*</alert>\s*%\}",
            lambda m: _stash(self._convert_alert(page, m.group(1), m.group(2))),
            body,
            flags=re.S,
        )

        # HTML <details><summary>...</summary>...</details> -> Obsidian collapsible callouts
        body = re.sub(
            r"<details\b[^>]*>\s*<summary\b[^>]*>(.*?)</summary>(.*?)</details>",
            lambda m: _stash(self._convert_details(page, m.group(1), m.group(2))),
            body,
            flags=re.S | re.I,
        )

        # 2. Split remaining text by fenced code blocks
        out_parts: list[str] = []
        for is_code, chunk in split_code_fences(body):
            if is_code:
                out_parts.append(clean_code_fence(chunk))
            else:
                out_parts.append(self._convert_markdown_chunk(page, chunk))
        result = "".join(out_parts)

        # 3. Restore stashed block conversions
        for token, rendered in placeholders.items():
            result = result.replace(token, rendered)

        # Collapse excessive blank lines (3+ -> 2)
        result = re.sub(r"\n{3,}", "\n\n", result)
        return result.strip()

    # ---- Page Renderers ----

    def _build_article_properties(self, page: PageMeta) -> dict[str, Any]:
        fm = page.frontmatter
        extra = fm.get("extra", {}) if isinstance(fm.get("extra"), dict) else {}
        tax = fm.get("taxonomies", {}) if isinstance(fm.get("taxonomies"), dict) else {}

        props: dict[str, Any] = {
            "title": page.title,
            "aliases": [page.title] if page.title != page.slug else None,
            "type": page.section,
        }
        if fm.get("description"):
            props["description"] = str(fm["description"])
        if fm.get("date"):
            props["date"] = fm["date"]
        if fm.get("updated"):
            props["updated"] = fm["updated"]
        if fm.get("authors"):
            props["authors"] = [str(a) for a in fm["authors"]]
        if page.draft:
            props["draft"] = True

        raw_tags = tax.get("tags", [])
        norm_tags = [t for t in (normalize_obsidian_tag(str(x)) for x in raw_tags) if t]
        # Deduplicate preserving order
        props["tags"] = list(dict.fromkeys(norm_tags))

        props["url"] = f"{self.base_url}{page.url_path}"

        if extra.get("banner"):
            dest_rel = self.register_attachment(page, str(extra["banner"]))
            if dest_rel:
                props["banner"] = make_wikilink(dest_rel)

        related_links: list[str] = []
        for rel_path in extra.get("related_posts", []) or []:
            rel_page, _ = self.resolve_zola_target(str(rel_path))
            if rel_page is not None:
                related_links.append(make_wikilink(rel_page.note_target, rel_page.title))
        if related_links:
            props["related"] = related_links

        return props

    def render_article(self, page: PageMeta) -> str:
        fm = page.frontmatter
        extra = fm.get("extra", {}) if isinstance(fm.get("extra"), dict) else {}

        props = self._build_article_properties(page)
        sections: list[str] = []

        # Banner embed at top if present
        if extra.get("banner"):
            dest_rel = self.register_attachment(page, str(extra["banner"]))
            if dest_rel:
                alt = str(extra.get("banner_alt") or page.title)
                sections.append(make_wikilink(dest_rel, alt, embed=True))

        # Duckquill statement boxes (archive, trigger, disclaimer)
        if isinstance(extra.get("archive"), str) and extra["archive"].strip():
            sections.append(
                format_callout("warning", self.convert_body(page, extra["archive"]), title="Archived")
            )
        if isinstance(extra.get("trigger"), str) and extra["trigger"].strip():
            sections.append(
                format_callout("caution", self.convert_body(page, extra["trigger"]), title="Trigger Warning")
            )
        if isinstance(extra.get("disclaimer"), str) and extra["disclaimer"].strip():
            sections.append(
                format_callout("info", self.convert_body(page, extra["disclaimer"]), title="Disclaimer")
            )

        body_md = self.convert_body(page, page.body)
        if body_md:
            sections.append(body_md)

        # Related posts section for easy navigation & graph view
        related_items: list[str] = []
        for rel_path in extra.get("related_posts", []) or []:
            rel_page, _ = self.resolve_zola_target(str(rel_path))
            if rel_page is not None:
                related_items.append(f"- {make_wikilink(rel_page.note_target, rel_page.title)}")
        if related_items:
            sections.append("## Related Posts\n\n" + "\n".join(related_items))

        frontmatter_yaml = dump_yaml_frontmatter(props)
        content = "\n\n".join(sections)
        return f"{frontmatter_yaml}\n\n{content}\n" if content else f"{frontmatter_yaml}\n"

    def render_project(self, page: PageMeta) -> str:
        fm = page.frontmatter
        extra = fm.get("extra", {}) if isinstance(fm.get("extra"), dict) else {}

        aliases: list[str] = []
        if page.title != page.slug:
            aliases.append(page.title)
        if extra.get("course_code"):
            aliases.insert(0, f"{extra['course_code']}: {page.title}")

        tags: list[str] = ["project"]
        for field_name in ("category", "subcategory"):
            val = extra.get(field_name)
            if val:
                nt = normalize_obsidian_tag(str(val))
                if nt and nt not in tags:
                    tags.append(nt)

        props: dict[str, Any] = {
            "title": page.title,
            "aliases": aliases or None,
            "type": "project",
            "category": extra.get("category"),
            "subcategory": extra.get("subcategory"),
            "course_code": extra.get("course_code"),
            "description": str(fm["description"]) if fm.get("description") else None,
            "date": fm.get("date"),
            "year": extra.get("year"),
            "tags": tags,
            "url": f"{self.base_url}{page.url_path}",
            "source_url": extra.get("source_url"),
            "app_url": extra.get("app_url"),
            "itch_url": extra.get("itch_url"),
            "pypi_url": extra.get("pypi_url"),
            "platformio_url": extra.get("platformio_url"),
        }

        blog_post_page: PageMeta | None = None
        if extra.get("blog_post"):
            blog_post_page, _ = self.resolve_zola_target(str(extra["blog_post"]))
            if blog_post_page is not None:
                props["blog_post"] = make_wikilink(blog_post_page.note_target, blog_post_page.title)

        screenshot_rel: str | None = None
        if extra.get("screenshot"):
            screenshot_rel = self.register_attachment(page, str(extra["screenshot"]))
            if screenshot_rel:
                props["cover"] = make_wikilink(screenshot_rel)

        sections: list[str] = []

        # Quick links block mirroring project.html
        link_lines: list[str] = []
        if extra.get("app_url"):
            action_label = str(extra.get("action_label") or "Run the app")
            link_lines.append(f"- [{action_label}]({extra['app_url']})")
        if extra.get("itch_url"):
            link_lines.append(f"- [View on itch.io]({extra['itch_url']})")
        if extra.get("source_url"):
            link_lines.append(f"- [Source code]({extra['source_url']})")
        if extra.get("pypi_url"):
            link_lines.append(f"- [PyPI]({extra['pypi_url']})")
        if extra.get("platformio_url"):
            link_lines.append(f"- [PlatformIO]({extra['platformio_url']})")
        for item in extra.get("links", []) or []:
            if isinstance(item, dict) and item.get("url"):
                link_lines.append(f"- [{item.get('label', item['url'])}]({item['url']})")
        if blog_post_page is not None:
            link_lines.append(
                f"- Blog post: {make_wikilink(blog_post_page.note_target, blog_post_page.title)}"
            )

        if screenshot_rel:
            alt = str(extra.get("screenshot_alt") or page.title)
            sections.append(make_wikilink(screenshot_rel, alt, embed=True))

        body_md = self.convert_body(page, page.body)
        if body_md:
            sections.append(body_md)

        if link_lines:
            sections.append("## Links\n\n" + "\n".join(link_lines))

        frontmatter_yaml = dump_yaml_frontmatter(props)
        content = "\n\n".join(sections)
        return f"{frontmatter_yaml}\n\n{content}\n" if content else f"{frontmatter_yaml}\n"

    def render_papers(self, page: PageMeta) -> str:
        fm = page.frontmatter
        extra = fm.get("extra", {}) if isinstance(fm.get("extra"), dict) else {}

        props: dict[str, Any] = {
            "title": "Papers",
            "aliases": [page.title] if page.title != "Papers" else None,
            "type": "papers",
            "description": str(fm["description"]) if fm.get("description") else None,
            "tags": ["papers", "research"],
            "url": f"{self.base_url}{page.url_path}",
        }

        sections: list[str] = []
        intro = self.convert_body(page, page.body)
        if intro:
            sections.append(intro)

        def _render_paper_entry(entry: dict[str, Any], *, link_label: str = "Paper") -> str:
            title = str(entry.get("title", ""))
            year = entry.get("year")
            authors = entry.get("authors")
            venue = entry.get("venue")
            url = entry.get("url")
            code_url = entry.get("code_url")
            blog_post = entry.get("blog_post")
            note = entry.get("note")

            heading = f"### {title}"
            if year:
                heading += f" ({year})"

            lines = [heading]
            if authors:
                lines.append(f"- **Authors:** {authors}")
            if venue:
                lines.append(f"- **Venue:** {venue}")
            if note:
                lines.append(f"- **Note:** {note}")

            entry_links: list[str] = []
            if url:
                entry_links.append(f"[{link_label}]({url})")
            if code_url:
                entry_links.append(f"[Code]({code_url})")
            if blog_post:
                bp_page, _ = self.resolve_zola_target(str(blog_post))
                if bp_page is not None:
                    entry_links.append(make_wikilink(bp_page.note_target, f"Blog post: {bp_page.title}"))
            if entry_links:
                lines.append(f"- **Links:** {' · '.join(entry_links)}")

            return "\n".join(lines)

        papers = extra.get("papers", []) or []
        if papers:
            blocks = [_render_paper_entry(p, link_label="Paper") for p in papers]
            sections.append("## Research Papers\n\n" + "\n\n".join(blocks))

        contributed = extra.get("contributed", []) or []
        if contributed:
            blocks = [_render_paper_entry(p, link_label="Paper") for p in contributed]
            sections.append("## Contributed Work\n\n" + "\n\n".join(blocks))

        patents = extra.get("patents", []) or []
        if patents:
            blocks = [_render_paper_entry(p, link_label="Patent") for p in patents]
            sections.append("## Patents\n\n" + "\n\n".join(blocks))

        frontmatter_yaml = dump_yaml_frontmatter(props)
        content = "\n\n".join(sections)
        return f"{frontmatter_yaml}\n\n{content}\n"

    # ---- Run ----

    def export(self) -> ExportStats:
        self.discover()

        if self.clean and not self.dry_run and self.output_dir.exists():
            for subdir in ("blog", "creative", "projects", "attachments"):
                target = self.output_dir / subdir
                if target.exists():
                    shutil.rmtree(target)
            papers_file = self.output_dir / "Papers.md"
            if papers_file.exists():
                papers_file.unlink()

        for page in self.all_pages:
            if page.section in ("blog", "creative"):
                rendered = self.render_article(page)
            elif page.section == "projects":
                rendered = self.render_project(page)
            elif page.section == "papers":
                rendered = self.render_papers(page)
            else:
                continue

            dest = self.output_dir / page.note_rel_path
            if not self.dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(rendered, encoding="utf-8")
            self.stats.notes_written += 1

        return self.stats


def build_arg_parser() -> argparse.ArgumentParser:
    repo_default = pathlib.Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Export Zola website articles (blog, creative, projects, papers) to Obsidian Markdown.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=pathlib.Path,
        default=repo_default / "obsidian-export",
        help="Destination directory (e.g. a folder inside your Obsidian vault). Default: ./obsidian-export",
    )
    parser.add_argument(
        "--content-dir",
        type=pathlib.Path,
        default=repo_default / "content",
        help="Path to Zola content directory. Default: ./content",
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="Canonical site base URL (defaults to base_url in config.toml).",
    )
    parser.add_argument(
        "--include-drafts",
        action="store_true",
        help="Include pages marked draft = true (excluding theme demo pages unless --include-demos is set).",
    )
    parser.add_argument(
        "--include-demos",
        action="store_true",
        help="Also include Duckquill theme demo posts (quill-demo, quill-demo-2).",
    )
    parser.add_argument(
        "--clean",
        action="store_true",
        help="Remove previously exported blog/, creative/, projects/, attachments/, and Papers.md before exporting.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run conversion and report stats/warnings without writing files.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    repo_root = pathlib.Path(__file__).resolve().parent.parent

    exporter = ObsidianExporter(
        repo_root=repo_root,
        content_dir=args.content_dir,
        output_dir=args.output,
        base_url=args.base_url,
        include_drafts=args.include_drafts,
        include_demos=args.include_demos,
        clean=args.clean,
        dry_run=args.dry_run,
    )
    stats = exporter.export()

    mode = "[dry-run] " if args.dry_run else ""
    print(f"{mode}Exported {stats.notes_written} notes and {stats.attachments_copied} attachments to {args.output}")
    if stats.skipped_drafts:
        print(f"Skipped {len(stats.skipped_drafts)} draft/demo page(s): {', '.join(stats.skipped_drafts)}")
    if stats.warnings:
        print(f"Warnings ({len(stats.warnings)}):", file=sys.stderr)
        for w in stats.warnings:
            print(f"  - {w}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
