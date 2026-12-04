# Naming: what lands where

`<p>` = project bead prefix; `<x>` = phase letter/name; `<repo>` = repository directory.

Status: **existing** = sc-agent convention (first project using this process); **owner** = owner-stated; **proposal** = undecided.

| Thing | Name | Status |
|---|---|---|
| Phase epic | id `<p>-phase-<x>`, title `phase-<x>: <one line>` | existing |
| Plan branch / worktree | `plan/phase-<x>` / `<repo>-worktrees/plan/phase-<x>`, off trunk | owner |
| Integration branch / worktree | `integrate/phase-<x>` / `<repo>-worktrees/integrate/phase-<x>`, off trunk or planning's named branch | owner |
| Hexide plugin | `[plugin] profile = "hexide_bd:PhaseProfile"` | owner (Rand Q35, 15:45) |
| Phase file | `.atm-bd/phase-<x>.toml`; render with sc-compose from profile's `phase-<x>.toml.j2`; implementation status: `../../hexide-swarm/references/scripts-needed.md`; layout below | owner |
| Intent, anchors | `docs/plans/phase-<x>/intent.md`, `anchors.json`, `anchors.md`; anchor ids `ANC-nnn` | existing |
| Records | `docs/<module>/requirements/`, `docs/<module>/adr/`; cross-module: `docs/requirements/`, `docs/adr/` | existing |
| Module boundaries | `boundaries/<module>/<module>.toml` | existing |
| Wave bead | Phase child containing its wave's dev, review and finding beads (ADR-HXB-0001) | proposal |
| Dev bead | Wave child; module identified by label or assignee (ADR-HXB-0001) | proposal |
| Parallel work | Coordinating parent and subtask children per `parallel-work.md` rule 9 | owner |
| Fix and QA in FINAL wave | Finding children; fix blocks QA (ADR-HXB-0001) | proposal |
| Hexide and quality-mgr review beads | Wave children blocked by that wave's dev beads (ADR-HXB-0001) | proposal |
| Finding bead | Child of discovering wave (ADR-HXB-0001) | proposal |
| Phase post-mortem | Phase child blocked by every finding (ADR-HXB-0001) | proposal |
| Wave-0 (scratch) branch | `scratch/phase-<x>`, first stack layer on integration branch | as run |
| Wave branch / worktree | `scratch/phase-<x>-<wave>`; one main worktree per wave, matching main worktree in each other repository it touches; additional parallel worktrees per `parallel-work.md` rule 9 | owner (main worktrees); as run (name) |
| Wave architect | teammate `hex-arch-<wave>` | owner |
| Dev agent / dev bead assignee (set at pour) | `<level>-<short>-<prefix>`; e.g. `f-types-agt` = fast, module `sc-agent-types`, project bead prefix `agt`; level `f`, `n` or `h`; no wave | owner |
| Module short name | One `module:<short>` label per module (`sc-agent-types` = `types`) | owner (Rand Q35, 15:45) |
| Decision bead | Phase-bead child | owner (Rand Q35, 15:45) |
| ATM task id | Bead id | existing |
| Dev commit | First line `<bead id>: <bead title>`; trailer `Bead: <bead id>` | proposal |

## Phase file and close hook

Shared phase-file fields: `phase`, `team` (one team), `[[hooks]]`, `[[cron]]`, optional `external_repo`, and `[plugin]` with `profile = "<package>:<Class>"` and plugin-specific keys. Hexide uses `hexide_bd:PhaseProfile`. Look up ADR-ABD-0001 through `records.md` for the phase config contract.

Plan against ADR-ABD-0003's shared dev/fix close hook; the hexide plugin supplies `verify_dev_evidence`. The hook checks closed status and inbox; it neither assigns the next bead nor walks parents. QA's close hook is a separate design.

Wave graph and fix-to-finding `related` links: ADR-HXB-0001 and `parallel-work.md`. Resolve record ids using `records.md`.
