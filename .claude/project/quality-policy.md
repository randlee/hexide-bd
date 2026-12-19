# Repository Quality Policy

This file contains repository-specific QA policy. Reusable agents and skills
read this file rather than embedding repository names, commands or
exceptions in their own prompts. It is per repository, not per profile.

## Repository Baseline

- Default comparison branch: `develop`
- Records: `docs/<module>/requirements/` and `docs/<module>/adr/`
  (modules `hexide-bd`, `hexide-lite`); ids `REQ-HXB-NNNN`, `NFR-HXB-NNNN`,
  `ADR-HXB-NNNN`
- Phase plans: `docs/plans/phase-<x>/`
- Developer roster: `.atm.toml` and the ATM roster (`atm members --team
  hexide-bd`) are authoritative for live identities.

## Reviewer Policy

- Wave review: `hexide-bd-reviewer`; aggressive on the first wave (first two
  when three or more are planned), conservative on the last one or two, normal
  between (Rand 15 Dec) and the quality-mgr wave review, both blocked by the
  wave's dev beads (ADR-HXB-0001)
- Triage: `hexide-bd-architect` turns every finding into a next-wave fix bead,
  a decline with its reason, or a decision
- Plan review: `hexide-bd-reviewer` with `scope.kind: plan`; plan hardening
  uses `plan-scope-reviewer`, `critical-plan-reviewer` and `ceremony-qa`
- Phase end: phase review, findings audit and architect final review, per
  `plugins/hexide-bd/references/phase-lifecycle.md`

## Validation Policy

- Tests: `uv run --python 3.12 --no-project --with-requirements
  plugins/hexide-bd/tests/requirements.txt --with atm-bd pytest tests plugins/hexide-bd/tests`
- Format: `uvx ruff@0.17.6 format --check .`
- Types: `pyright` (`.github/workflows/pyright.yml`)
- Profile compiles: `atm-bd compile hexide-bd-lite`
  (`.github/workflows/profile-compile.yml`)
- Shipped Python line budget: `.github/workflows/line-budget.yml`
- Mermaid diagrams parse: `.github/workflows/mermaid.yml`
- Wheel content: `.github/scripts/run-consumer-preflight.sh`

## Plan Naming

| Thing | Form | Example |
|---|---|---|
| Phase id | next unused letter, lower case, in order a, b, c ... z, aa, ab | `b` |
| Plan directory | `docs/plans/phase-<x>/` | `docs/plans/phase-a/` |
| Phase branch | `integrate/phase-<x>`, cut from `develop` | `integrate/phase-b` |
| Wave branch | `scratch/phase-<x>-<n>` | `scratch/phase-b-1` |
| Worktree directory | equals the branch name | `hexide-bd-worktrees/scratch/phase-b-1` |

Phases named before this rule (`h1pre`, `h1rep`, `h1w2`, `h1w3`, `h1w4`, `rpt`)
keep their names.

## Governed Interfaces

- The `atm_bd.plugins` entry point `hexide-bd-lite = "hexide_bd:PhaseProfile"`
  (`pyproject.toml`).

## Repository Exceptions

None.
