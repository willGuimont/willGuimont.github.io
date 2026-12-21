+++
title = "r2_lidar_icp"
description = "A readable Python implementation of Iterative Closest Point (ICP) for LiDAR odometry"
date = 2021-10-28
weight = 346
[extra]
category = "Tools & Experiments"
subcategory = "Algorithms & Experiments"
app_url = "https://youtu.be/9I7yZk28Vi0"
action_label = "Watch the demo"
source_url = "https://github.com/willGuimont/r2_lidar_icp"
screenshot = "thumbnail.jpg"
screenshot_alt = "LiDAR point-cloud registration and odometry trajectory produced by r2_lidar_icp"
+++

`r2_lidar_icp` is a clean, modular Python implementation of the Iterative Closest Point (ICP) algorithm for LiDAR odometry, designed to be easy to read, inspect, and modify.

It structures registration as an explicit pipeline — preprocessing and downsampling, correspondence matching, outlier rejection, transformation estimation, and iterative alignment. You can [watch it in action on YouTube](https://youtu.be/9I7yZk28Vi0).
