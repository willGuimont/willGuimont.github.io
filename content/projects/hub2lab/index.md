+++
title = "Hub2Lab"
description = "An Odin CLI tool for mirroring GitHub repositories to GitLab or backing them up locally"
weight = 330
[extra]
year = 2026
category = "Tools & Experiments"
subcategory = "Tools"
source_url = "https://github.com/willGuimont/hub2lab"
screenshot = "project.svg"
screenshot_alt = "Repositories syncing in parallel from GitHub to GitLab and local backup"
+++

Hub2Lab is a command-line utility written in Odin for mirroring GitHub repositories to GitLab or keeping local backups up to date.

It supports two workflows:

- `sync`: creates missing repositories on GitLab, clones or updates each repository locally (with Git LFS support), and pushes updates to GitLab in parallel.
- `download`: clones or pulls all repositories into a local backup directory.

Both commands support `--dry-run`, `--threads` (`-j`), and `--output-dir` (`-o`).
