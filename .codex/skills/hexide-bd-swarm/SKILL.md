---
name: hexide-bd-swarm
description: Install and run the Hexide swarm profile.
version: 0.1.27
---

## Install

1. `uv tool install atm-bd --with hexide-bd`; `atm-bd profiles` must list `hexide-bd-swarm`.
2. `atm-bd install hexide-bd-swarm --repo <repo>`.
3. `atm-bd start --phase <x>`.
4. `atm hook list --phase <x>` and `atm cron list` show the phase's hooks and cron.

Use the installed `hexide-bd` skill for phase work in swarm mode.
