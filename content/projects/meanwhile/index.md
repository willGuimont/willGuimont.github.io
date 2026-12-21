+++
title = "meanwhile"
description = "A Python utility that runs queued jobs automatically while you are away from your computer"
date = 2022-01-10
weight = 336
[extra]
category = "Tools & Experiments"
subcategory = "Tools"
source_url = "https://github.com/willGuimont/meanwhile"
screenshot = "project.svg"
screenshot_alt = "An idle timer triggering queued background jobs when the user steps away from the computer"
+++

`meanwhile` is a small Python automation tool that watches for user inactivity and launches queued jobs from a JSON list once you step away from your computer.

```bash
python meanwhile --job example_job.json --delay 10 --workdir workdir
```
