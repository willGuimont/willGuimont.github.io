+++
title = "godin"
description = "The board game Go written in Odin with raylib"
weight = 310
[extra]
year = 2026
category = "Tools & Experiments"
subcategory = "Games"
source_url = "https://github.com/willGuimont/godin"
screenshot = "screenshot.png"
screenshot_alt = "Screenshot of godin running a Go game on a 9 by 9 board"
+++

`godin` is a desktop implementation of Go written in Odin and rendered with [raylib](https://www.raylib.com/). It models the board as a graph to handle stone groups, liberties, captures, ko state history, dead-stone removal, and territory scoring.

Run it locally with Odin:

```bash
odin run . -vet -strict-style
```
