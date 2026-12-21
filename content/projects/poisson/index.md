+++
title = "poisson"
description = "Fast Poisson-disk sampling implemented in Odin and visualized with raylib"
date = 2026-01-12
weight = 340
[extra]
category = "Tools & Experiments"
subcategory = "Algorithms & Experiments"
source_url = "https://github.com/willGuimont/poisson"
screenshot = "project.svg"
screenshot_alt = "Blue-noise points distributed evenly across a plane with a minimum separation radius"
+++

`poisson` is an Odin implementation of Robert Bridson's [*Fast Poisson Disk Sampling in Arbitrary Dimensions*](https://www.cs.ubc.ca/~rbridson/docs/bridson-siggraph07-poissondisk.pdf), inspired by [Jason Davies's Poisson-disc sampling visualization](https://www.jasondavies.com/poisson-disc/).

It uses a spatial background grid and area-uniform annulus sampling to generate evenly spaced blue-noise point sets in linear time, visualized interactively with [raylib](https://www.raylib.com/).

```bash
odin run . -vet -strict-style
```
