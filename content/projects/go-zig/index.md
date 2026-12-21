+++
title = "go-zig"
description = "The board game Go written in Zig with raylib"
date = 2023-12-28
weight = 312
[extra]
category = "Tools & Experiments"
subcategory = "Games"
source_url = "https://github.com/willGuimont/go-zig"
screenshot = "screenshot.png"
screenshot_alt = "Screenshot of go-zig running a Go game on a 9 by 9 board"
+++

`go-zig` is a desktop implementation of Go on a 9×9 board written in Zig and rendered with [raylib](https://www.raylib.com/).

Like [godin](@/projects/godin/index.md), it models board intersections as a graph to handle liberties, captures, dead-stone removal, and territory scoring.
