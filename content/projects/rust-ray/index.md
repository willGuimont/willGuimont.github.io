+++
title = "rust_ray"
description = "A signed-distance-field ray marcher written in Rust with SDL2"
date = 2022-02-03
weight = 344
[extra]
category = "Tools & Experiments"
subcategory = "Algorithms & Experiments"
source_url = "https://github.com/willGuimont/rust_ray"
blog_post = "blog/2021-03-16-ray-marching/index.md"
screenshot = "screenshot.png"
screenshot_alt = "Smoothly blended 3D spheres rendered with ray marching in rust_ray"
+++

`rust_ray` is a Rust and SDL2 implementation of sphere-traced ray marching using signed distance fields (SDFs), supporting smooth CSG blending and surface normal shading.

It builds on the ray marching technique and smooth-union primitives explored in the accompanying [Ray marching](@/blog/2021-03-16-ray-marching/index.md) post.
