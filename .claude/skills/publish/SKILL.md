---
name: publish
description: "/publish: pour release/formulas/hexide-release.formula.toml.j2 so hexide-bd's publish steps are followed exactly."
---

# /publish

Pour `release/formulas/hexide-release.formula.toml.j2` with a sc-compose `attach` request under the current phase root, with: `channel` = stable, `publish_command` = /sc-publish:publishing, `branch` = develop, `base_commit` (40-hex develop head), `phase`, `phase_lead` = hex-lead, `publisher` = hex-publisher.

Cron then assigns each bead in order. Do nothing else.
