---
name: prerelease
description: Prerelease hexide-bd: pour release/formulas/hexide-prerelease.formula.toml.j2. Use for /prerelease.
---

# /prerelease

1. Pour `release/formulas/hexide-prerelease.formula.toml.j2` with a sc-compose `attach` request under the current phase root. Variables: `phase`, `version`, `branch`, `base_commit` (40-hex), `phase_lead` (hex-lead), `publisher` (hex-publisher), `approver` (arch-hex or hex-lead; never the owner), `pr`.
2. Cron assigns each bead in order. The publisher runs the sc-publish workflows the bead names; this skill and the formula never restate them.
3. When `install_land` closes, pour `release/formulas/hexide-walkthrough.formula.toml.j2` with the same values plus `atm_bd_version`.
