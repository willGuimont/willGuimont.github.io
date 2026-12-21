+++
title = "brainfuck-excel"
description = "A Brainfuck interpreter built entirely inside a Microsoft Excel spreadsheet"
date = 2021-01-02
weight = 348
[extra]
category = "Tools & Experiments"
subcategory = "Algorithms & Experiments"
app_url = "https://docs.google.com/spreadsheets/d/1jM3uDts4-NAEBKoTjXUl6loZ80uriQ5JJknW4EYtlEI/edit?usp=sharing"
action_label = "Open the spreadsheet"
source_url = "https://github.com/willGuimont/brainfuck-excel"
screenshot = "project.svg"
screenshot_alt = "Spreadsheet cells executing Brainfuck instructions across a memory tape"
+++

`brainfuck-excel` is a working Brainfuck interpreter implemented inside a spreadsheet (`Brainfuck.xlsx`), also playable directly in Google Sheets.

> Your scientists were so preoccupied with whether or not they could, they didn't stop to think if they should.

The workbook tracks the instruction pointer, data pointer, loop nesting, and memory tape directly in spreadsheet cells so Brainfuck programs evaluate step by step as formulas.
