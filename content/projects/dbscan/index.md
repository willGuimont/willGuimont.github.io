+++
title = "DBSCAN"
description = "A from-scratch Python implementation of DBSCAN density-based clustering"
date = 2018-09-15
weight = 358
[extra]
category = "Tools & Experiments"
subcategory = "Algorithms & Experiments"
source_url = "https://github.com/willGuimont/DBSCAN"
screenshot = "project.svg"
screenshot_alt = "Two non-linear point clusters separated by density with isolated noise points"
+++

A from-scratch Python implementation of **DBSCAN** (Density-Based Spatial Clustering of Applications with Noise), complete with an example script and visualization.

Unlike centroid-based methods such as k-means, DBSCAN discovers clusters of arbitrary shape by expanding dense ε-neighborhoods and flags sparse, isolated points as noise without needing to specify the number of clusters up front.
