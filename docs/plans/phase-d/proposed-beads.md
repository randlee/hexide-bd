# phase-d proposed beads (NOT poured; awaiting Rand's sign-off)

| Wave | Bead | Waits on |
|---|---|---|
| 1 | QA + merge #311 (task.start, task.assign, hook-strategy) | — |
| 1 | QA + merge #313 (both closes, launcher, worktree docs) | #311 |
| 1 | Doc fixes: sweep N1,N2,N4,N5,N6; review F1–F5, M1–M4, M6–M8, M10, M12; reference list into repo (if Rand agrees) | — |
| 1 | Hook ADRs 0003/0004/0006/0007 -> Accepted at merge; ADR-0007 Jev pointer | merges |
| 1 | REQ-HXB-0017 / ANC-142: create plugins/hexide-bd-lite/ (lite-only: the hexide-bd-lite skill + lite registry info); plugins/hexide-bd/ stays shared (Rand 16 Dec) | #313 merged |
| 2 | Define cron with Rand (worktree lookup, stderr skips, hold message, exit), lock cron.yaml | Rand's cron decisions |
| 2 | hxd-opae: adopt atm-bd Bd.ids (#448, 0.25.37) | 0.25.37 release |
| 2 | Carried: hook_check adoption, gantt_adopt, hxd-phase-c.22 remainder | — |
| 2 | Carried: hook-test deletion | Rand's review |
| 3 | Delete workarounds + lower ceiling as atm-bd phase d lands: #449, #450, #454, same_agent | atm-bd phase d |
