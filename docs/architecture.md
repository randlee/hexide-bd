# hexide-bd architecture

hexide-bd supplies phase-management profiles built on atm-bd. Records live in
`docs/hexide-bd/` and `docs/hexide-lite/`: requirements and NFRs are under
`requirements/`, and architecture decisions are under `adr/`.

## Layers

| Layer | Where | What it owns |
|---|---|---|
| Profile | `plugins/hexide-bd/__init__.py` | Extends atm-bd's core profile and supplies queue warnings |
| Hook entry points | `plugins/hexide-bd/skills/hexide-bd-lite/scripts/`, `task_start_hook_impl.py`, `task_assign_hook_impl.py`, `task_close_hook_impl.py` | Launches the selected profile environment and routes task assign, start and close requests |
| Hook policy | `hexide_hook_io.py`, `hexide_close_common.py`, `dev_fix_task_close.py`, `qa_task_close.py`, `hexide_names.py` | Scopes hooks to the phase and verifies dev and QA close evidence |
| Scheduling | `plugins/hexide-bd/simple_cron.py`, `hexide_worktree.py` | Closes eligible parents, finds ready work and assigns it against the wave worktree |
| Review | `plugins/hexide-bd/review_impl.py`, `skills/hexide-bd/scripts/review.py` | Builds and launches a review from an assignment |
| Reports | `plugins/hexide-bd/references/hexide-phase-collect.py`, `hexide-report-render.py` | Collects phase data and renders the phase and wave reports |
| Definitions | `plugins/hexide-bd/references/`, `roles/`, `agents/`, `bases/` | Supplies assignment templates, roles, agents and shared phase formulas |

Paths in the hook policy, scheduling and review rows are under
`plugins/hexide-bd/` unless otherwise shown. The profile uses atm-bd for
installation, bead access, compile checks and shared protocol types.

Hook rules: [hook-strategy.md](../plugins/hexide-bd/diagrams/hook-strategy.md).

## Profiles

`hexide-bd-lite` uses the current team for wave development;
`hexide-bd-swarm` uses a dedicated wave roster. Their profile packages are
`plugins/hexide-bd/` and `plugins/hexide-bd-swarm/`, and both use the
`hexide-bd-base` formulas.
