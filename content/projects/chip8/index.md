+++
title = "chip8"
description = "A CHIP-8 virtual machine and emulator written in Rust"
date = 2020-05-25
weight = 352
[extra]
category = "Tools & Experiments"
subcategory = "Algorithms & Experiments"
source_url = "https://github.com/willGuimont/chip8"
screenshot = "project.svg"
screenshot_alt = "Title card for chip8, a CHIP-8 virtual machine written in Rust"
+++

`chip8` is a CHIP-8 emulator written in Rust with configurable display scaling, a 16-key hexadecimal keypad mapped to the keyboard (`1–4`, `Q–R`, `A–F`, `Z–V`), and bundled ROMs.

```bash
cargo run --release -- --rom rom/PONG2 --scale 10
```
