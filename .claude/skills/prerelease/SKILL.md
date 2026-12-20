---
name: prerelease
description: "/prerelease: pour release/formulas/hexide-release.formula.toml.j2 so hexide-bd's prerelease steps are followed exactly."
---

# /prerelease

Pour `release/formulas/hexide-release.formula.toml.j2` with a sc-compose `attach` request under the current phase root, with: `channel` = prerelease, `publish_command` = /sc-publish:prerelease --publish (sc-publish rejects an explicit version; its tag script picks it), `branch` = develop, `base_commit` (40-hex develop head), `phase`, `phase_lead` = hex-lead, `publisher` = hex-publisher.

Cron then assigns each bead in order. Do nothing else.
