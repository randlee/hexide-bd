# Phase d findings audit

Pinned stack top (lands on develop): 463d5c775243fc42522d6b12555db8c5e57fff17. Inventory: 81 findings (bd list --all -l phase-d -l stage:finding). Fixed and landed: 45; rejected: 36; unresolved: none.

```
hxd-phase-d.4 | 7a0ea2d | landed yes
hxd-phase-d.5 | 463d5c775243fc42522d6b12555db8c5e57fff17 | landed yes
hxd-phase-d.7 | rejected | Obsolete: the fold d5feb9a was replaced by unfold bacb2bf; #311 merged at 3ec422a with one
hxd-phase-d.8 | bacb2bf | landed yes
hxd-phase-d.9 | 918368a | landed yes
hxd-phase-d.10 | 3261e04 | landed yes
hxd-phase-d.11 | 3261e04 | landed yes
hxd-phase-d.12 | 399f660 | landed yes
hxd-phase-d.13 | 399f660 | landed yes
hxd-phase-d.14 | 399f660 | landed yes
hxd-phase-d.15 | be3301d | landed yes
hxd-phase-d.16 | 48e0717 | landed yes
hxd-phase-d.17 | 3fa0e1a | landed yes
hxd-phase-d.18 | c5a95f6 | landed yes
hxd-phase-d.19 | 286acec33a1f5bd1adaec44aa9df21cac0e10131 | landed yes
hxd-phase-d.20 | fa98844 | landed yes
hxd-phase-d.21 | f6e949df236433e90c4d6b6937e571645cff7d5f | landed yes
hxd-phase-d.22 | f6e949df236433e90c4d6b6937e571645cff7d5f | landed yes
hxd-phase-d.23 | 751665c | landed yes
hxd-phase-d.24 | 25a3d600b6574e77b078488c9cb0d0520a4c6e97 | landed yes
hxd-phase-d.25 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.26 | 6e50ac776b2bd94f6cd60e8e49ca972af003c681 | landed yes
hxd-phase-d.27 | rejected | declined: simple_cron.py at 9d14d47 has no profile-name copies; profile is a parameter (li
hxd-phase-d.28 | rejected | declined: __init__.py at 9d14d47 has no nested getattr; uses ctx.profile directly -- arch-
hxd-phase-d.29 | rejected | declined: the phase report is owner-frozen except the 11 Dec Gantt list (Rand 15 Dec, hxd-
hxd-phase-d.30 | rejected | declined: the phase report is owner-frozen except the 11 Dec Gantt list (Rand 15 Dec, hxd-
hxd-phase-d.31 | rejected | declined: the phase report is owner-frozen except the 11 Dec Gantt list (Rand 15 Dec, hxd-
hxd-phase-d.32 | 463d5c775243fc42522d6b12555db8c5e57fff17 | landed yes
hxd-phase-d.33 | 463d5c775243fc42522d6b12555db8c5e57fff17 | landed yes
hxd-phase-d.34 | rejected | declined: the phase report is owner-frozen except the 11 Dec Gantt list (Rand 15 Dec, hxd-
hxd-phase-d.35 | rejected | declined: the phase report is owner-frozen except the 11 Dec Gantt list (Rand 15 Dec, hxd-
hxd-phase-d.36 | rejected | declined: the phase report is owner-frozen except the 11 Dec Gantt list (Rand 15 Dec, hxd-
hxd-phase-d.37 | rejected | improvement; one shared include is blocked by sc-compose#1228 (sibling include fails to re
hxd-phase-d.38 | rejected | improvement; the shared step include is blocked by sc-compose#1228
hxd-phase-d.39 | rejected | improvement; every current scope is a path with a slash and renders correctly; no record r
hxd-phase-d.40 | rejected | low confidence; the aggressive agent is deliberately hexide's own copy and the normal agen
hxd-phase-d.41 | 751665c | landed yes
hxd-phase-d.42 | 751665c | landed yes
hxd-phase-d.43 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.44 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.45 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.46 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.47 | rejected | declined: review_impl.py:47 is the interactive review launcher, run under the caller's tim
hxd-phase-d.48 | rejected | the counter and ceiling are set by #317 and Rand's 17 Dec rulings, and budgets are frozen;
hxd-phase-d.49 | 2f25e1c | landed yes
hxd-phase-d.50 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.51 | c5f5870e17db6c73c23a7164be6665ec5226d6cf | landed yes
hxd-phase-d.52 | rejected | declined: bootstrap.py at 9d14d47 no longer reads .atm-bd/python; fallback gone -- arch-he
hxd-phase-d.53 | rejected | declined: blank lines in rendered close reports: cosmetic, no reader affected -- arch-hex
hxd-phase-d.54 | rejected | declined/kept: shared fragment blocked by sc-compose#1228 (open); re-file when it ships
hxd-phase-d.55 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.56 | e45e214 | landed yes
hxd-phase-d.66 | rejected | duplicate of hxd-phase-d.64 (P0 fix bead already open)
hxd-phase-d.67 | rejected | declined: operator error (arch-hex removed hexide from the atm-bd tool env), not a code de
hxd-phase-d.68 | rejected | declined: source is sc-compose cron schedule #92 phase z (hex-quality), not hexide-bd code
hxd-phase-d.69 | rejected | declined: decision (a) keep rule 'every task uses --template', no hook code. Rand ruled th
hxd-phase-d.70 | rejected | declined: Rand rule 'validation at pour, not cron/hooks'; keeping the main checkout on dev
hxd-phase-d.71 | 9d14d47 | landed yes
hxd-phase-d.72 | ff76935 | landed yes
hxd-phase-d.73 | e45e214 | landed yes
hxd-phase-d.74 | 2f25e1c | landed yes
hxd-phase-d.75 | 2f25e1c | landed yes
hxd-phase-d.76 | 2f25e1c | landed yes
hxd-phase-d.77 | 2f25e1c | landed yes
hxd-phase-d.78 | 2f25e1c | landed yes
hxd-phase-d.79 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.80 | rejected | declined: code deleted by the minimal router at 9d14d47 (file removed) -- arch-hex
hxd-phase-d.81 | e45e214 | landed yes
hxd-phase-d.82 | 80d2209 | landed yes
hxd-phase-d.83 | rejected | declined: Rand 18 Dec, 'fail fast is basically saying crash the team'; a failed tick skips
hxd-phase-d.84 | 9d14d47 | landed yes
hxd-phase-d.85 | rejected | declined: doctor stays minimal; hook/cron code never grows (Rand 18 Dec). -- arch-hex
hxd-phase-d.86 | rejected | duplicate: hxd-phase-d.wave3-lower_ceiling, moved to wave 5. -- arch-hex
hxd-phase-d.87 | 80d2209 | landed yes
hxd-phase-d.88 | 2f25e1c | landed yes
hxd-phase-d.89 | rejected | declined: queue_warnings feeds atm-bd queues, not cron -- arch-hex
hxd-phase-d.90 | 2f25e1c | landed yes
hxd-phase-d.115 | dd9515d | landed yes
hxd-phase-d.116 | dd9515d | landed yes
hxd-phase-d.117 | dd9515d | landed yes
hxd-phase-d.118 | 463d5c775243fc42522d6b12555db8c5e57fff17 | landed yes```
