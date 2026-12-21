+++
title = "cignals"
description = "A small C Unix daemon that sends desktop notifications via libnotify to remind you to move"
date = 2026-06-01
weight = 328
[extra]
category = "Tools & Experiments"
subcategory = "Tools"
source_url = "https://github.com/willGuimont/cignals"
screenshot = "project.svg"
screenshot_alt = "A C background daemon sending periodic movement reminder notifications via libnotify"
+++

`cignals` is a lightweight Unix daemon written in C that sends periodic desktop notifications via `libnotify` to remind you to get up and move around.

It stores runtime state under `$XDG_RUNTIME_DIR/cignals`, supports live interval adjustments, and ships with Bash completions:

```bash
cignals start --interval 60
cignals status
cignals set interval 45
cignals stop
```
