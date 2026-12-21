+++
title = "transformers"
description = "Readable, heavily commented PyTorch implementations of Transformer architectures for research"
date = 2023-03-23
weight = 342
[extra]
category = "Tools & Experiments"
subcategory = "Algorithms & Experiments"
source_url = "https://github.com/willGuimont/transformers"
blog_post = "blog/2023-03-23-transformers/index.md"
screenshot = "project.svg"
screenshot_alt = "Tokens flowing through multi-head self-attention connections in a Transformer block"
+++

`transformers` is a collection of modular, heavily commented PyTorch implementations built to make Transformer architectures easy to read, modify, and experiment with in research.

It includes implementations of the original Transformer, Parallel Transformer, PerceiverIO, Vision Transformer (ViT), a character-level language model, and several positional encodings (sinusoidal, relative, learnable, and [learnable Fourier features](@/projects/learnable-fourier-positional-encoding/index.md)).

Install directly from GitHub:

```bash
pip install git+https://github.com/willGuimont/transformers
```
