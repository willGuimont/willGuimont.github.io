+++
title = "Mobile Robotics"
description = "Laboratories, ROS 2 robot stack, and ESP32 firmware for Université Laval's mobile robotics course"
weight = 270
[extra]
year = 2024
category = "Pedagogy"
course_code = "GLO-4001 / GLO-7021"
screenshot = "project.svg"
screenshot_alt = "Course card for GLO-4001 / GLO-7021 Mobile Robotics at Université Laval"
[[extra.links]]
label = "glo4001"
url = "https://github.com/norlab-ulaval/glo4001"
[[extra.links]]
label = "glo4001-ros"
url = "https://github.com/norlab-ulaval/glo4001-ros"
[[extra.links]]
label = "glo4001-esp32-robot"
url = "https://github.com/norlab-ulaval/glo4001-esp32-robot"
+++

Teaching material and robotics software stack for **GLO-4001 / GLO-7021** (*Introduction à la robotique mobile*) at Université Laval.

Over four offerings (Winter 2022; Fall 2022, 2023, and 2024), I helped migrate the laboratories to ROS and Gazebo simulation during the pandemic, then transitioned the course back to physical Waveshare Wave Rover platforms powered by Jetson Orin boards, 2D LiDARs, OAK-D Lite cameras, infrared sensors, and IMUs. I also built an abstraction layer (`robmob`) on top of ROS 2 so students can focus on mobile robotics algorithms in Python and Jupyter notebooks.

- [norlab-ulaval/glo4001](https://github.com/norlab-ulaval/glo4001): Laboratory notebooks, assignments, and the `robmob` Python abstraction layer.
- [norlab-ulaval/glo4001-ros](https://github.com/norlab-ulaval/glo4001-ros): ROS 2 packages, sensor drivers, and launch files running on the onboard Jetson Orin.
- [norlab-ulaval/glo4001-esp32-robot](https://github.com/norlab-ulaval/glo4001-esp32-robot): Lower-level ESP32 firmware handling PID speed control, IMU readings, and UART JSON communication for the Waveshare UGV robots.
