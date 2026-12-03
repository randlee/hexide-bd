# Naming: what lands where

`<p>` is the project's bead prefix, `<x>` the phase letter or name, `<repo>` the repository directory.

Status column: **existing** = already the convention in the first project that ran this process (sc-agent); **owner** = stated by the owner; **proposal** = not decided.

| Thing | Name | Status |
|---|---|---|
| Phase epic | id `<p>-phase-<x>`, title `phase-<x>: <one line>` | existing |
| Plan branch / worktree | `plan/phase-<x>` / `<repo>-worktrees/plan/phase-<x>`, off the trunk | owner |
| Integration branch / worktree | `integrate/phase-<x>` / `<repo>-worktrees/integrate/phase-<x>`, off the trunk or the branch named in planning | owner |
| Hexide plugin | `[plugin] profile = "hexide_bd:PhaseProfile"` | proposal, for Rand (names are his) |
| Phase file | `.atm-bd/phase-<x>.toml`, rendered from the profile’s `phase-<x>.toml.j2` with sc-compose (template not yet written; atm-bd abd-kof); see phase-file layout below | owner |
| Intent, anchors | `docs/plans/phase-<x>/intent.md`, `anchors.json`, `anchors.md`; anchors are `ANC-nnn` | existing |
| Records | `docs/<module>/requirements/`, `docs/<module>/adr/`; cross-module records in `docs/requirements/`, `docs/adr/` | existing |
| Module boundaries | `boundaries/<module>/<module>.toml` | existing |
| Wave bead | Child of the phase; contains that wave’s dev, review and finding beads (ADR-HXB-0001) | proposal |
| Dev bead | Child of its wave; module is identified by label or assignee (ADR-HXB-0001) | proposal |
| Parallel work | One coordinating parent bead with one child per parallel agent or subagent; the parent brief assigns coordination and merging to its assignee (wave-flow rule 9) | owner |
| Fix and QA in FINAL wave | Children of their finding; the fix blocks QA (ADR-HXB-0001) | proposal |
| Hexide and quality-mgr review beads | Children of the wave, blocked by that wave’s dev beads (ADR-HXB-0001) | proposal |
| Finding bead | Child of the wave that found it (ADR-HXB-0001) | proposal |
| Phase post-mortem | Child of the phase, blocked by every finding (ADR-HXB-0001) | proposal |
| Wave-0 (scratch) branch | `scratch/phase-<x>`, the first layer of the stack on the integration branch | as run |
| A wave's branch / worktree | `scratch/phase-<x>-<wave>`, one main worktree per wave; a matching main worktree in each other repository the wave touches; additional parallel worktrees follow wave-flow rule 9 | owner (one main per wave); as run (the name) |
| Wave architect | teammate name `hex-arch-<wave>` | owner |
| Dev agent, and a dev bead's assignee set at pour | `<level>-<short>-<prefix>`, for example `f-types-agt` (fast, module `sc-agent-types`, prefix `agt`); level letter `f`, `n` or `h`; no wave in the name | owner |
| Module short name | `module:<short>` label, one per module (`sc-agent-types` is `types`) | proposal, for Rand (names are his) |
| Decision bead | Child of the phase bead | proposal, for Rand (names are his) |
| ATM task id | the bead id | existing |
| Dev commit | first line `<bead id>: <bead title>`, trailer `Bead: <bead id>` | proposal |

## Phase file and close hook

The shared phase-file fields are `phase`, `team`, `[[hooks]]`, `[[cron]]`, optional `external_repo`, and a `[plugin]` table with `profile = "<package>:<Class>"` and plugin-specific keys. The proposed hexide package and class are in the table above, for Rand to decide. The `team` field names one team. Look up ADR-ABD-0001 through `records.md` for the phase config contract.

Plan against the shared dev/fix close hook in ADR-ABD-0003; the hexide plugin supplies `verify_dev_evidence`. The close hook does not assign the next bead. The QA close hook is a separate design.

The wave graph and fix-to-finding `related` links are in ADR-HXB-0001 and `docs/hexide-lite/wave-flow/wave-flow.md`; resolve record ids using `records.md`. The table marks the decision-bead placement and short-name label as proposals for Rand.
