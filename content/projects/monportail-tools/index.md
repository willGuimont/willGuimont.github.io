+++
title = "monportail_tools"
description = "Python scripts to generate grading templates and prepare feedback folders for bulk upload on Université Laval's monPortail"
date = 2023-11-02
weight = 334
[extra]
category = "Tools & Experiments"
subcategory = "Tools"
source_url = "https://github.com/willGuimont/monportail_tools"
screenshot = "project.svg"
screenshot_alt = "An Excel grade sheet and feedback template generating comment files and preparing structured folders for bulk upload on monPortail"
+++

`monportail_tools` is a small collection of Python scripts for managing assignment grading and preparing feedback files for bulk upload on **monPortail** (Université Laval).

It covers both ends of the grading workflow — generating comment templates before grading and packaging completed feedback files into the directory structure expected by monPortail:

- **`generate_student_comment_files.py`** — reads a monPortail Excel grade sheet, filters out withdrawn students, and creates per-student folders populated with a base `.docx` feedback template.
- **`generate_team_comment_files.py`** — generates numbered team feedback templates across one or more courses.
- **`rename_comment_files.py`** — prepares graded feedback files for bulk upload on monPortail by parsing team numbers and organizing files into the required `Equipe N/` directory hierarchy.
