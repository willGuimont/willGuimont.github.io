+++
title = "I2CTarget"
description = "An Arduino library for writing I²C target (non-controller) devices"
date = 2026-12-20
weight = 214
[extra]
category = "Libraries"
platformio_url = "https://registry.platformio.org/libraries/willguimont/I2CTarget"
source_url = "https://github.com/willGuimont/I2CTarget"
screenshot = "project.svg"
screenshot_alt = "An I²C controller board communicating with an Arduino configured as an I²C target over SCL and SDA lines"
+++

I2CTarget is an Arduino library for writing I²C target (slave / non-controller) devices. It makes it straightforward to turn an Arduino board into an addressable I²C peripheral that receives commands and responds to read requests from an I²C controller.

The library is packaged for the [PlatformIO Registry](https://registry.platformio.org/libraries/willguimont/I2CTarget) and includes paired controller and target examples for Arduino Uno and Mega. For other Arduino libraries, see [CanControl](@/projects/cancontrol/index.md) and [Revduino](@/projects/revduino/index.md).
