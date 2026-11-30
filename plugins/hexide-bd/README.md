# hexide-bd plugin

Hexide: hexagonal architecture (ports and adapters) with onion-style layering, plus four rules: flat layers, data over code, errors as values, one source of truth.

Orchestration for planning and building a phase the Hexide way, on beads (bd) and ATM. The architecture itself (its records, defaults and guidelines such as deterministic tests) lives in the `hexide` repository and is not copied here.

## Where things live

| Repository | Holds |
|---|---|
| `hexide` | the architecture: decision records, defaults, guidelines, and any skill that involves neither ATM nor beads |
| `hexide-bd` (this one) | the orchestration skills and agents, which need ATM and beads |
| `atm-bd` | the shared tool and types crate the orchestration runs on |

A document this plugin refers to from `hexide` lands at the same path in the destination repository as it has in `hexide`. The hexide-bd installer or packager pulls it from the `hexide` repository; it is not vendored here. No installer exists yet.

## Orchestration skills

| Skill | For | State |
|---|---|---|
| `hexide-planning` | writing the plan; one plan serves both orchestration skills | written, not run |
| `hexide-swarm` | large phases: agents launched and shut down per module, a per-wave architect | written, not run |
| `hexide-lite` | easy or small tasks and phases, or when the user wants slower, hands-on control: the Hexide process with no agent spawning, on the existing team. A small cron dispatches any bead assigned to a teammate | not written; being prototyped in sc-agent phase-n |

`hexide-lite` and `hexide-swarm` install side by side and the user selects which to use. The swarm's cron does what the lite cron does, plus the swarm checks.

| Skill | Does |
|---|---|
| `hexide-planning` | Gets the plan written: epic, plan and integration branches, intent, anchors, then a check-and-fix loop over records, modules and one feature of beads per module, until mechanical checks print nothing |
| `hexide-swarm` | Builds in waves: one dev agent per module on a shared worktree, a per-wave architect, a Hexide review every wave, QA scheduled with the wave, mvp-done, then simplify |

| Agent | Does |
|---|---|
| `hexide-architect` | Named teammate `hex-arch-<wave>`; owns one wave |
| `hexide-dev` | Runs as `<level>-<short>-<prefix>` (for example `f-types-agt`); one dev bead at a time in one module; commits with the bead id |
| `hexide-reviewer` | Read-only review of one scope; findings as beads |
| `hexide-planner` | Applies one fix list to one module's plan |
| `hexide-simplify` | After mvp-done, proposes removals for one module |

## Status: 0.1.0

- Written from the first run, done by hand on 29 Nov 2026 (`skills/hexide-swarm/references/run-1.md`), and the owner's statements of that day.
- Skills and agents only. Hexide runs on atm-bd as a profile (`skills/hexide-swarm/references/atm-bd-profile.md`); the profile, its cron script and close hook, and the other pieces are specified and **not written** (`skills/hexide-swarm/references/scripts-needed.md`). No installer.
- Nothing here has been run as written. Wave 0 was run once by hand; wave 1 onward, bead-driven dispatch and the planning loop have not been run.
- References mark each rule as the owner's, existing convention, or proposal.

## Conventions

Written to `docs/claude-code-skills-agents-guidelines.md` (v0.7) of randlee/synaptic-canvas: versioned frontmatter, fenced JSON envelopes, registry with skill constraints, CLI verification as Step 1, named-teammate pattern for the swarm and the architect.

Two names depart from that document's naming convention and are kept because the owner chose them: the skill `hexide-swarm` (not a gerund) and the agents (role names, not noun-verb).

The project supplies its own QA teammate, requirement, architecture and boundary reviewers, ceremony screen, blast-radius triage, record template and anchoring skill; this plugin names them by role only.
