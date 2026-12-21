# Phase j intent

Rand, 21 Dec (via pyr), verbatim:

> We need to check ci and fix on next wave, we do NOT stop work. I.e. qa and hexide review -> triage do not wait. quality mgr should have an additional ci report delivered when ci completes.

Carried into phase j: drop `close_parents ->` from the `simple_cron.py:1` docstring.

Epic: hxd-phase-j. Phase-lead: hex-lead. Architect (plans it): arch-hex.

## Proposed plan items (not anchors; Rand creates and locks any anchor)

- Item 1 (Rand 21 Dec): "quality mgr should have an additional ci report delivered when ci completes." The hexide-wave-end formula gains a quality-mgr CI step for the wave PR's frozen head that files one finding bead (stage:finding) per red check.
- Item 2 (Rand 21 Dec): "we do NOT stop work. I.e. qa and hexide review -> triage do not wait." quality_wave_review closes as soon as its review is done and never stays open for CI; triage needs only the reviews; no wave-end step depends on quality_wave_ci. The CI report is a separate, later delivery whose findings the next triage picks up.
- Item 3 (Rand 21 Dec): "check ci and fix on next wave." A red check is a defect: triage pours its fix into the next wave and never defers it; final-wave CI findings go to the phase-end integration fixes.
- Item 4 (carried, phase i): simple_cron.py:1's docstring no longer names close_parents, which the tick does not call.
- Item 5: folded into item 6 (pyr, 21 Dec: devs run their bead's scoped commands and cite each in a typed gates entry with command, closing sha and exit code; a gate cited green that CI shows red is filed as a false close).
- Item 6 (Rand 21 Dec, via pyr): "I designed hexide-bd to operate in swarm mode, all agents working on one branch per wave. Everything is verified once at end of wave. leads keep trying to spin off worktrees and create 'cargo queue' ... But for all the cargo runs, we never verify the most important thing." One wave-end step runs the repo-declared full gates once on the pinned frozen head and files a finding per red gate for triage; lead guidance: devs share the wave branch, with no per-dev worktrees or cargo queues. Open for Rand: pyr reads 'Do not let the sprint finish until everything fixed' as: the wave isn't done until the full run and CI are green, with red fixed on the same wave branch before the wave closes. That conflicts with items 2 and 3 ('check ci and fix on next wave', 'qa and hexide review -> triage do not wait').
