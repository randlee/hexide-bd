---
name: hexide-bd
version: 0.1.1
description: Run Hexide bead-based waves with /hexide-bd --lite or --swarm; modes choose the roster while sharing the same orchestration.
requires:
  cli:
    - name: bd
      minimum_version: 1.3.0
    - name: git
    - name: gh
    - name: atm
    - name: atm-bd
---

# Hexide BD

Hexide: hexagonal ports/adapters, onion layering, flat layers, data over code, errors as values, one source of truth.
Invoke `/hexide-bd --lite` or `/hexide-bd --swarm`; select exactly one mode. Lite selects current team devs by `level:`; swarm uses a fresh dedicated `hexide-bd-dev` per crate and a per-wave `hexide-bd-architect`. Modes differ only in roster. Both follow `../../references/parallel-work.md` rule 2. QA and review run once after all wave work, never per bead.
This behavioural spec governs named teammates. `bd ready` determines readiness. Repeat until lead and architect label a wave FINAL (Convergence).
A module is one owned unit: crate, package, another repository, dependency or dependant, in any language.

## Step 1 — Verify CLI Installation

```bash
for c in bd git gh atm atm-bd; do command -v "$c" >/dev/null && echo "ok $c" || echo "MISSING $c"; done
bd version           # stop below 1.3.0
gh stack --version   # check gh-stack extension
```

Missing/off-PATH CLI: read `../../references/installation-and-troubleshooting.md` before proceeding; do not continue without the CLI.

## Scope

- **Wave 0** (scratch): beside planning, one agent per module, all parallel on one worktree, to a fixed contract.
- **Wave 1 onward**: `/hexide-bd --lite` or `/hexide-bd --swarm` after plan reaches trunk and trunk merges into integration; see `hexide-bd-planning`, `../hexide-bd-planning/references/start-and-transition.md`.

## Roles

| Role | Who | Lives |
|---|---|---|
| Lead | team lead | phase; oversees dispatch, lands stack |
| Architect | scripted `hexide-bd-architect`, named `hex-arch-<wave>` | one wave; restarts from wave in progress |
| Dev | `hexide-bd-dev` as `<level>-<short>-<prefix>` (swarm; lite: current dev by `level:`); f fast, n normal, h hard; max one/module | first ready bead until none remain, then shutdown |
| Hexide reviewer | `hexide-bd-reviewer` per active vertical slice | one review |
| QA | project QA teammate and reviewers | wave QA beads |
| Oversight | agent speaking with owner | phase; receives escalated decisions |

The architect restarts each wave, reading only files and beads; no agent leads across waves.

## Wave Lifecycle

Bead briefs and dispatch: `../../references/wave-lifecycle.md`; phase start/end: `../hexide-bd-planning/references/start-and-transition.md`; legacy scripts/profile: `scripts/`; release status: `../../references/scripts-needed.md`.

1. **Plan.** Prepare single-module dev briefs (`../../references/dev-bead.md`), within/between-module edges, a Hexide report bead and QA beads blocked by dev beads; modules may have several ordered beads.
2. **Wave start.** Pour from `.beads/formulas/` via `bd mol pour`, including `branch = scratch/phase-<x>-<wave>` and `worktree`; Q25 permits pouring during the current wave. At wave start the lead uses `/sc-git-worktree` to create a `/sc-gh-stack` layer on the pushed stack top, sets `base_commit`, and pushes the wave branch before dispatch. Link the layer now; open its PR after dev. Create matching worktrees in touched repositories; parallel worktrees follow `../../references/parallel-work.md` rule 9.
3. **Dev.** The atm-bd cron closes parents bottom-up then assigns released ready beads to their pour-set assignees: at most one in-progress bead per crate (REQ-HXB-0001), all modules at once (`../../references/atm-bd-profile.md`). Commit and close per `../../references/commits.md`; request missing lower-module items, never edit them (`../../references/requests.md`).
4. **Hexide review.** Every wave, assign one reviewer/active vertical slice, scoped to developing boundaries. Require a cross-cutting reviewer for changed dependency edges, public ports or assigned larger scope. Reports are beads.
5. **QA.** Once after all wave work, never per bead; scope to wave, with full phase-end review. Apply ceremony screen and blast-radius triage to every QA's findings (`../../references/qa-and-review.md`).
6. **Architect.** Alongside QA, consume findings as filed, rule on requests, answer/escalate decision beads (`../../references/decisions.md`), settle leftovers and make wave's final commit.
7. **Next wave.** Architect pours from phase static context, Hexide report and QA results, reports, then ends. Next wave gets a fresh architect.

Declare **mvp-done** when all QA fixes are verified. Then run Hexide and `hexide-bd-simplify` loops with QA spot checks and end-to-end tests. End phase with phase-ending review; lead lands stack.

## Convergence

Each wave has Hexide and quality-mgr reviews. Architect triages findings into next-wave dev tasks, links each fix with `bd dep add <fix> <finding> -t related`, and declines churn. Lead and architect pick FINAL; convergence means real-bug findings fall and code shrinks to baseline. Decision/sources: ADR-HXB-0001.

## Sub-Agent Orchestration

In swarm, the Hexide atm-bd profile launches/shuts down roster devs; teammates never spawn roster devs. Lite uses the current team. Spawn reviewers and simplify agents with `run_in_background: true`. Max one dev/module; reviewers cannot build while devs build.

| When | Agent | Input | Returns |
|---|---|---|---|
| cron-ready dev bead | `hexide-bd-dev` as `<level>-<short>-<prefix>` | bead ID as ATM task ID | close JSON: status, commit, requests, issues |
| every wave | `hexide-bd-reviewer` | worktree, scope, report bead | JSON: finding beads, counts |
| after mvp-done | `hexide-bd-simplify` | worktree, one module, report bead | JSON: proposal beads, lines removable |
| leftover fix | `hexide-bd-dev` | fix bead in module | JSON: status, commit |

Coordinate builds/tests one at a time per worktree. Own worktrees are allowed at greater processor cost.

## Structured Status Contract

At each wave end, the wave owner messages the lead the fenced JSON defined in `../../agents/hexide-bd-architect.md`: final commit, clean worktree, requests, leftovers, decisions, next wave, mvp-done.

## Rules

- Merge record updates to trunk, then cherry-pick to stack top. Never edit records on wave branches.
- No undocumented features: public items/behaviours absent from records are findings.
- Tests satisfy requirements. QA flags code without tests. This process never asks for more tests.
- No per-task QA or separate sanity agent: bead-ID commit and close-hook checks evidence bead closure.
- State lives in beads; no file tracks state.
- No owner questions during waves. Decisions are beads.

Implementation status/manual fallbacks: `../../references/scripts-needed.md`.
