# Phase lifecycle

Owner: Rand, 5 Dec 2026. The same for hexide-bd-lite and hexide-bd-swarm; the modes differ only in roster (`skills/hexide-bd/SKILL.md`).

"There should beads for all reviews/triage poured as part of plan." (Rand)

## Plan

1. Plan
2. Plan hardening, with QA review and validation
3. Plan docs merge to `develop`

## Waves

4. `atm-bd start --phase <x>`
5. Each wave, wave-1 to wave-last: wave-end review (quality-mgr + `hexide-bd-reviewer`), then `hexide-bd-architect` triage (pours fix beads). "Declined finding is closed with reason. Findings with fix have reference or edge to fix." (Rand)
6. Fix all findings

## Land

7. Land stack
8. PR to `develop` (or base)
9. Phase-end review + post-mortem + `hexide-bd-architect` final review. "Post-mortem verifies every finding has fix that landed (or finding was rejected with reason)." (Rand)
10. Fixes
11. Complete the PR to `develop`
12. `atm-bd stop --phase <x>`. "Cron stops only at `atm-bd stop --phase <x>`" (Rand, 15:34, phaseprofile-design.md).
