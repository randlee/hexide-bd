# hexide-bd

Orchestration for AI agent teams that build software the [Hexide](https://github.com/randlee/hexide) way. hexide-bd ships two profiles, **hexide-bd-lite** and **hexide-bd-swarm**. Both are built on the [atm-bd](https://pypi.org/project/atm-bd/) orchestration framework: ATM carries the messages and tasks, and beads (`bd`) holds the work graph.

Website: https://randlee.github.io/hexide-bd/ · Source: https://github.com/randlee/hexide-bd

## What sets hexide-bd apart

- **A defined architecture that spans repositories.** Hexide is hexagonal architecture (ports and adapters) with onion-style layering and four rules: flat layers, data over code, errors as values, one source of truth. hexide-bd extends the pattern across repositories. A module is an owned crate, package, repository, dependency or dependant, and the plan prescribes how work coordinates across all of them.
- **Requirements-based design, strictly held.** Work traces to REQ, NFR and ADR records. The owner's statements are captured as numbered anchors in the owner's own words. Plans and delivered sprints are judged against anchors and records with [judge-jev](https://github.com/randlee/judge-jev), so the work cannot drift from what was asked.
- **Highly parallel agent execution.** Independent work runs at the same time in the one wave worktree on separate modules, each with its own owned paths and contracts. A wave is a review cycle, not a dependency step, so parallelism goes into agents, not extra waves.
- **Removal of unnecessary code.** After the MVP is done, simplify agents propose removals module by module. The architect carries a phase-wide removal table into the phase-end report.
- **Independent review at every wave.** QA and wave review run once all of a wave's work is in. Then architect triage, a findings audit and an architect final review. Findings become beads and are fixed in later waves. Nothing merges without a closed QA bead that cites CI, review and anchor evidence.
- **One source of truth.** Every orchestration decision is read from beads and ATM, never from separate state files, so every agent and person sees the same state.
- **Deterministic tests only.** Flaky tests are banned by design. A test that depends on timing, races or load is rebuilt to run on controlled inputs.
- **Stacked PRs that land once.** Each wave lands as a stack of pull requests that only grows on top. CI and QA gate the top, fixes go above rather than rewriting history, and the stack merges once.
- **A process that improves itself.** Each phase ends with a retrospective that files process-improvement beads, and a phase report records what each agent was assigned, claimed and closed.

## The two profiles

| Profile | Team | Use it when |
|---|---|---|
| `hexide-bd-lite` | The current team: devs are chosen by level | A standing team works through a phase |
| `hexide-bd-swarm` | A dedicated dev per crate and an architect per wave | You want the most parallelism |

The modes differ only in roster; both run the same wave flow, reviews and gates.

## Quick start

```python
import subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "hexide-bd"], check=True)
subprocess.run(["atm-bd", "install", "hexide-bd-lite"], check=True)
subprocess.run(["atm-bd", "start", "--phase", "<x>"], check=True)
```

To upgrade from `hexide-bd-lite`, first run `python -m pip uninstall hexide-bd-lite`, then `python -m pip install hexide-bd`.

Hook rules: [hook-strategy.md](diagrams/hook-strategy.md).

`atm-bd install` copies the profile's skills, roles and hooks into the repository. The phase file `.atm-bd/phase-<x>.toml` selects `hexide_bd:PhaseProfile`, the team and the phase root. `atm-bd stop --phase <x>` disables the phase hooks and schedule.

Then plan and run:

- `/hexide-bd-planning --lite|--swarm` writes the bead-based phase plan.
- `/hexide-bd --lite|--swarm` runs the waves; `/hexide-bd hot-fix` runs a hot fix.

## Roles

| Role | Does |
|---|---|
| Lead | Plans the phase, pours it into beads and decides from the sources |
| `hexide-bd-architect` | Owns one wave: triages findings, rules on requests, keeps the removal table |
| `hexide-bd-dev` | Works one dev bead at a time in one module and commits with the bead id |
| Quality manager | Runs QA on each wave and the findings audit |
| `hexide-bd-reviewer` | Read-only review of one scope; findings as JSON |
| `hexide-bd-simplify` | After MVP is done, proposes removals for one module |

## Phase lifecycle

1. **Plan.** Anchors and records are captured, and the plan is judged and poured as beads.
2. **Wave 0.** One agent per module builds to a fixed contract, all in parallel.
3. **Waves 1 to n.** Devs take ready beads. Then QA, review, architect triage, findings audit and architect final review; fixes go into the next wave.
4. **MVP done.** Once the QA fixes are verified, simplify loops remove what is not needed.
5. **Land.** The stack merges once. A retrospective and the phase report close the phase.

## Related

- [atm-bd](https://pypi.org/project/atm-bd/): the orchestration framework these profiles run on.
- [Hexide](https://github.com/randlee/hexide): the architecture, its records and guidelines.
- [judge-jev](https://github.com/randlee/judge-jev): the judge for requirements, plans and delivered work.

## License

MIT
