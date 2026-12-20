---
name: publish
description: "/publish <version>: pour release/formulas/hexide-release.formula.toml.j2 so hexide-bd's publish steps are followed exactly."
---

# /publish <version>

Pour `release/formulas/hexide-release.formula.toml.j2` with a sc-compose `attach` request under the current phase root, with: `channel` = stable, `version`, `tag` = v<version>, `publish_command` = /sc-publish:publishing <version>, `branch` = develop, `base_commit` (40-hex develop head), `phase`, `phase_lead` = hex-lead, `publisher` = hex-publisher.

Cron then assigns each bead in order. Do nothing else.
