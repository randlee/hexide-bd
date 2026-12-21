# Phase j intent

Rand, 21 Dec (via pyr), verbatim:

> We need to check ci and fix on next wave, we do NOT stop work. I.e. qa and hexide review -> triage do not wait. quality mgr should have an additional ci report delivered when ci completes.

Carried into phase j: drop `close_parents ->` from the `simple_cron.py:1` docstring.

Epic: hxd-phase-j. Phase-lead: hex-lead. Architect (plans it): arch-hex.

## Draft anchors (await Rand's confirmation)

- ANC-J1 (Rand 21 Dec): "quality mgr should have an additional ci report delivered when ci completes." The hexide-wave-end formula gains a quality-mgr CI step for the wave PR's frozen head that files one finding bead (stage:finding) per red check.
- ANC-J2 (Rand 21 Dec): "we do NOT stop work. I.e. qa and hexide review -> triage do not wait." No wave-end step needs the CI step; QA, hexide review, triage and the wave report never wait for CI.
- ANC-J3 (Rand 21 Dec): "check ci and fix on next wave." A red check is a defect: triage pours its fix into the next wave and never defers it; final-wave CI findings go to the phase-end integration fixes.
- ANC-J4 (carried, phase i): simple_cron.py:1's docstring no longer names close_parents, which the tick does not call.
