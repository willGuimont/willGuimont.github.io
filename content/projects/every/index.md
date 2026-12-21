+++
title = "every"
description = "A tiny Rust CLI utility to run a shell command every N seconds"
date = 2024-12-14
weight = 332
[extra]
category = "Tools & Experiments"
subcategory = "Tools"
source_url = "https://github.com/willGuimont/every"
screenshot = "project.svg"
screenshot_alt = "A terminal showing periodic execution of a command on a fixed interval timer with every"
+++

`every` is a minimal Rust command-line utility that executes a command repeatedly on a fixed interval in seconds:

```bash
every 5 'echo "Hello, World!"'
```
