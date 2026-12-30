# William Guimont-Martin's Website

```bash
git submodule update --init --recursive

zola serve
# Draft mode will render posts with draft = true
zola serve --drafts
```

Theme: [Duckquill](https://duckquill.daudix.one/)

Math posts: [shared KaTeX prelude demo and command guide](content/demo/math/index.md).

## Obsidian Export

Export blog posts, creative writing, projects, and papers to Obsidian-compatible Markdown (YAML properties, wikilinks, callouts, attachments, normalized code blocks, and expanded math macros):

```bash
# Export published content to a folder inside an Obsidian vault
python3 scripts/export_obsidian.py -o /path/to/vault/Website --clean

# Include draft articles (skips Duckquill demo posts unless --include-demos is set)
python3 scripts/export_obsidian.py -o /path/to/vault/Website --include-drafts --clean

# Preview without writing files
python3 scripts/export_obsidian.py --dry-run
```

Run tests:

```bash
python3 -m unittest tests/test_export_obsidian.py
```
