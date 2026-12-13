# hexide-bd

hexide-bd website: https://randlee.github.io/hexide-bd/

Orchestration skills for AI agent teams that follow the [Hexide](https://github.com/randlee/hexide) architecture patterns: hexagonal architecture (ports and adapters) with onion-style layering, flat layers, data over code, errors as values, and one source of truth.

hexide-bd coordinates work through two tools:

- **ATM** for messaging, tasks and team membership.
- **beads (`bd`)** for the work graph: what is ready, who owns it and what it depends on.

The plan is captured as beads, and agents are dispatched from the ready set. Every orchestration decision is read from beads and ATM, never from separate state files.

## Installation

Install the wheel and then its assets into the repository:

```sh
python -m pip install hexide-bd
atm-bd install hexide-bd-lite
```

To upgrade from `hexide-bd-lite`, first run `python -m pip uninstall hexide-bd-lite`, then run `python -m pip install hexide-bd` before installing the profile.

## Compatibility with atm-bd

[atm-bd](https://github.com/randlee/atm-bd) installs the assets and registers Hexide’s own hook and cron. The phase file `.atm-bd/phase-<x>.toml` selects `hexide_bd:PhaseProfile`, the team and module entry points.

| Command | Purpose |
|---|---|
| `atm-bd start --phase <x>` | Register the phase hooks and dispatch schedule |
| `atm-bd stop --phase <x>` | Disable the phase hooks and schedules |

Phase layout: `plugins/hexide-bd/references/atm-bd-profile.md`.

## Skills

- `hexide-bd-planning [--lite|--swarm]` writes a bead-based phase plan; without a flag it reads the phase mode from the phase file.
- `hexide-bd --lite|--swarm` runs the common wave orchestration. Lite uses the current team; swarm uses a dedicated dev per crate and a per-wave architect.

## Repository layout

| Path | Contents |
|---|---|
| `plugins/hexide-bd/` | The plugin: skills, agents and tests. Details in [its README](plugins/hexide-bd/README.md) |
| `docs/notes/` | Design notes and owner decisions |

Architecture guidelines and any skill that depends on neither ATM nor beads, for example the deterministic-testing guide, live in the [hexide](https://github.com/randlee/hexide) repository. Documents referenced from there keep the same path here and are pulled in at install time, not copied.

## Status

0.1.0, early. Skills, agents, the own close hook and dev/fix + QA/review cron ship. LAND and swarm lifecycle remain incomplete. See `plugins/hexide-bd/references/scripts-needed.md`.

## License

See [LICENSE](LICENSE).
