+++
title = "hexago"
description = "Go played on a hexagonal or square board, written in Clojure"
date = 2023-07-17
weight = 314
[extra]
category = "Tools & Experiments"
subcategory = "Games"
source_url = "https://github.com/willGuimont/hexago"
screenshot = "screenshot.png"
screenshot_alt = "Screenshot of hexago running Go on a hexagonal board"
+++

`hexago` is an implementation of Go written in Clojure with [Quil](http://quil.info/) that supports both traditional square boards and hexagonal boards, where each stone has six neighbors instead of four.

You can see it in action in short demos on a [hexagonal board](https://youtube.com/shorts/vjFOJuLwWyA) and a [square board](https://youtube.com/shorts/pgtIYDKG8Rc).

Run either board variant with Clojure CLI:

```bash
clj -X:deps prep
clj -m main hexa 6    # Hexagonal board
clj -m main square 9  # Square board
```
