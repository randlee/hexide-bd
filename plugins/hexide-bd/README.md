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

- `hexide-bd-planning [--lite|--swarm]` writes the plan; the phase file supplies the default mode.
- `hexide-bd --lite|--swarm` runs the shared wave flow. Lite uses current team devs; swarm uses a dedicated dev per crate and a per-wave architect.

| Agent | Does |
|---|---|
| `hexide-bd-architect` | Named teammate `hex-arch-<wave>`; owns one wave |
| `hexide-bd-dev` | Runs as `<level>-<short>-<prefix>` (for example `f-types-agt`); one dev bead at a time in one module; commits with the bead id |
| `hexide-bd-reviewer` | Read-only review of one scope; findings as beads |
| `hexide-bd-planner` | Applies one fix list to one module's plan |
| `hexide-bd-simplify` | After mvp-done, proposes removals for one module |

## Status: 0.1.0

- Written from the first run, done by hand on 29 Nov 2026, and the owner's statements of that day.
- Hexide runs on atm-bd as a profile (`references/atm-bd-profile.md`); the swarm profile is unwritten and shared Q32 assignment pass awaits release; legacy lite scripts exist (`references/scripts-needed.md`). No installer.
- Nothing here has been run as written. Wave 0 was run once by hand; wave 1 onward, bead-driven dispatch and the planning loop have not been run.
- References mark each rule as the owner's, existing convention, or proposal.

## Conventions

Written to `docs/claude-code-skills-agents-guidelines.md` (v0.7) of randlee/synaptic-canvas: versioned frontmatter, fenced JSON envelopes, registry with skill constraints, CLI verification as Step 1, named-teammate pattern for the swarm and the architect.

The project supplies its own QA teammate, requirement, architecture and boundary reviewers, ceremony screen, blast-radius triage, record template and anchoring skill; this plugin names them by role only.
