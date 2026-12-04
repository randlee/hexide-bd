---
name: hexide-bd-planning
version: 0.1.1
description: Write a phase plan the Hexide way, as anchors, records, modules and a wave graph of beads, repeating a check-and-fix loop until mechanical plan checks print nothing. Use when starting a new phase, when the user says "plan phase", "hexide planning" or "write the plan", or when a plan must be good enough to start hexide-bd.
requires:
  cli:
    - name: bd
      minimum_version: 1.3.0
    - name: git
    - name: gh
    - name: sc-compose
    - name: atm
    - name: atm-bd
---

# Hexide BD Planning

Invoke `/hexide-bd-planning [--lite|--swarm]`; if omitted, read the mode from the phase file. Pass that mode to `/hexide-bd`.

Hexide combines hexagonal architecture (ports and adapters), onion-style layering, and four rules: flat layers, data over code, errors as values, one source of truth. Write the plan down; checks, not agents, decide readiness.
A module is one unit with one owner: a crate, package, another repository, dependency or dependant, in any language.

## Step 1 — Verify CLI Installation

```bash
for c in bd git gh sc-compose atm atm-bd; do command -v "$c" >/dev/null && echo "ok $c" || echo "MISSING $c"; done
bd version   # stop if older than 1.3.0
```

For a missing CLI or PATH entry, read `../../references/installation-and-troubleshooting.md`; do not proceed without the required CLI.

## Step 2 — Create the phase

Use `references/naming.md` for names and shared phase fields; look up REQ, NFR and ADR ids from hexide-bd or atm-bd per `references/records.md`.

1. Create the phase epic in beads.
2. Create the plan branch and worktree off the trunk.
3. Create the integration branch and worktree off the trunk or the branch the user names.
4. Use sc-compose to render `.atm-bd/phase-<x>.toml` from the profile’s `phase-<x>.toml.j2` template; never hand-edit the generated file.

The wave-0 (scratch) build may start now, beside planning, on the integration branch: see the `hexide-bd` skill.

## Step 3 — Intent and anchors

1. Write phase intent with the user.
2. Define anchors through user question-and-answer: one testable statement each, preserving the user's words verbatim.
3. Screen each anchor for quality; only the user locks it.

Use the project's anchoring skill if available.

## Step 4 — Iterate until the checks print nothing

Repeat in order until zero check lines and zero open review findings:

1. Run checks per `references/plan-checks.md`: each line is `<file or bead>: <what is wrong>. Fix: <what to write>`.
2. Run independent plan reviewers (Agent Delegation); findings are beads. Screen pushes for new records as `hexide-bd-architect` step 3.
3. Split lines and findings by module; dispatch one `hexide-bd-planner` per affected module with its fix list.
4. Repeat from 1.

Across rounds, planners write:

- **a. Records**: requirements and decisions using the project's record template, in each module's record folder.
- **b. Modules and responsibilities**: the named-layer record and each module's boundary file.
- **c. Beads**: phase → waves → dev, review and finding beads; the phase also holds the post-mortem. Attribute deliverables to modules by label or assignee, not parent. Size waves by review cadence; parallel work follows rule 9 and the strategy table in `../../references/parallel-work.md`. Each record/work bead has a brief; record briefs require covering every source obligation. Include delivered types/traits/method signatures as code, record ids and anchors. The architect labels each planned performance bead `hot-path:<NFR-id>` (ADR-HXB-0002; Rand 16:22). Edges run from beads needing another module's item to beads writing it. See `references/naming.md` for the graph and `references/start-and-transition.md` for pouring waves.

Turn decision-needed lines into decision beads under the phase; other modules continue.

## Step 5 — Transition

When checks exit 0, follow `references/start-and-transition.md`: merge plan to trunk, trunk to integration branch, then start `/hexide-bd` in the selected mode.

## Agent Delegation

Invoke agents through the Agent Runner (Task tool) in `agents/registry.yaml`.

| Operation | Agent | Returns |
|-----------|-------|---------|
| Fix one module's plan from its fix list | `hexide-bd-planner` | JSON: lines fixed, lines remaining, records and beads written, commit |
| Review the plan against the Hexide rules | `hexide-bd-reviewer` with `scope.kind: plan` | JSON: report bead, finding beads, counts |
| Review requirements, architecture and boundaries | the project's own requirement, architecture and boundary reviewers | findings as beads |

Run planners in parallel, at most four. Reviewers run in step 2 after the previous round's planners return, never beside them.

## Rules

- Only records and plan files from this skill land on trunk.
- Never edit checks, anchors or records to make a line disappear.
- Do not analyse without writing: a round changing no file and filing no bead fails; report it and stop.
- Do not ask the user what a record or anchor already decides.

Implementation status and manual fallbacks: `../../references/scripts-needed.md`.
