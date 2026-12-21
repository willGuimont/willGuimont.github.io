+++
title = "sjm"
description = "An OCaml CLI for managing and submitting SLURM jobs across multiple clusters"
date = 2023-05-02
weight = 335
[extra]
category = "Tools & Experiments"
subcategory = "Tools"
source_url = "https://github.com/willGuimont/sjm"
screenshot = "project.svg"
screenshot_alt = "A CLI terminal running sjm add, pull, run, and ps commands to dispatch SLURM jobs to remote compute clusters"
+++

`sjm` (**S**LURM **J**ob **M**anager) is an OCaml command-line tool for managing and submitting SLURM jobs across multiple remote clusters over SSH.

It lets you register SSH remotes (`sjm add`, `sjm ls`, `sjm rm`), pull repositories remotely (`sjm pull`), submit templated `sbatch` scripts with inline `KEY=VALUE` substitutions (`sjm run`), inspect active queues via `squeue` (`sjm ps`), cancel jobs (`sjm cancel`), and clean local or remote temporary caches (`sjm clr`, `sjm clr-remote`):

```bash
sjm add narval user@narval.alliancecan.ca
sjm pull narval my_project
sjm run narval test_job.sh NUMBER_GPU=2 CONFIG=my_config.yml
sjm ps narval
sjm cancel narval 4829104
```
