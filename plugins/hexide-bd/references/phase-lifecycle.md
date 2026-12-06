# Phase lifecycle

Owner: Rand (5 Dec 2026). Applies to hexide-bd-lite and hexide-bd-swarm alike. The modes differ only in who does the work: lite uses the team's current devs; swarm launches one `hexide-bd-dev` per crate and a fresh `hexide-bd-architect` per wave. The steps, owners and accountability below are the same in both.

## Plan

1. **Plan:** `hexide-bd-planning` writes the anchors, records, modules and wave beads. The plan pours a bead for every review and triage below: each wave's wave-end review and architect triage, the phase-end review, the post-mortem and the architect final review.
2. **Plan hardening:** QA reviews and validates the plan until its checks pass.
3. **Merge:** the plan docs merge to `develop`.

## Waves

4. **Start:** `atm-bd start --phase <x>`.
5. **Each wave (1 to last):**
   - devs do the wave's beads;
   - **wave-end review:** quality-mgr and `hexide-bd-reviewer`;
   - **triage:** `hexide-bd-architect` triages every finding and pours a fix bead for each accepted one into the next wave. A declined finding is closed with its reason.
6. **After the last wave:** fix all findings.

## Land

7. **Land the stack.**
8. **Open the PR** to `develop` (or the phase's base).
9. **Phase-end review:** the phase-end review, quality-mgr's post-mortem and the `hexide-bd-architect` final review. The post-mortem runs once and verifies that every finding has a fix that landed, at its commit, or was rejected with a reason.
10. **Fixes:** fix what the phase-end review finds.
11. **Complete the PR** to `develop`.
12. **Stop:** `atm-bd stop --phase <x>`. This is the only thing that stops the cron.
