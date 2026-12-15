# phase-b architect final review

Integration head: e93706089801c64f0bd9b7fa8fe94f379a2fdf48 (origin/integrate/phase-b). Reviewer: arch-hex. Triage bead: hxd-phase-b.phase_end-architect_final_review.

## Verdict
No new fix. Every phase-b finding has a triage_call, a reason, a decider and a triage bead: {'decision': 5, 'fix': 31}. Nothing open blocks landing. The wave-2 CI-red findings (.28 and .29) landed in fix_ci_red (5cc231b).

## Wave 2 outcomes (production .py delta, tests excluded)
| fix | budget | actual | commit |
|---|---:|---:|---|
| fix_hook_dedupe | -40 | -28 | bb3c960 |
| fix_entry_points | -50 | -98 | 0b374ca |
| fix_review_input | -15 | +22 | aa63142 |
| fix_installed_link | 0 | 0 | 8e93cee |
| fix_phase_report | -90 | -1 | 54d2703, d64093f |
| fix_ci_red | 0 | +28 | 5cc231b |
| **total** | **-195** | **-77** | |

Misses: fix_phase_report was budgeted from the full collector rewrite, which was rescoped to collector fixes (.20-.22) when atm-bd turned out to ship no renderer; the budget was not lowered at the rescope (my miss). fix_review_input grew by adding refusals and tests for bad input (.14). fix_ci_red fixed this phase's own pyright and format breakage.

## Phase findings-per-fix
Wave 1 triage: 20 findings to 4 fix beads (5:1), plus fix_phase_report later. Wave 2 was below Rand's ~10:1. From the next phase, triage groups by root cause and module and defers findings that don't share a fix.

## Carried to phase c (decision)
- .23: replace the bash renderer (ANC-001 bash-to-Python).
- .25: crate size.
- .27: no step creates a wave's scratch branch.
- .30: wave-2 budget misses.
- hxd-phase-rpt.27: waits on atm-bd's cancel field.

## Removal accounting (phase-wide)
| Crate | Estimated | Landed | Kept | Obsolete | Pending |
| --- | ---: | ---: | ---: | ---: | ---: |
| plugins/hexide-bd | 300 | 126 | 0 | 3 | 0 |

Landed = measured net production-line reduction per fix, counted once, on its first finding. Hexide has no sc-lint.toml, so these are git numstat measurements.

-- arch-hex@hexide-bd
