# hexide-bd

Orchestration skills for AI agent teams that follow the [Hexide](https://github.com/randlee/hexide) architecture patterns: hexagonal architecture (ports and adapters) with onion-style layering, flat layers, data over code, errors as values, and one source of truth.

hexide-bd coordinates work through two tools:

- **ATM** for messaging, tasks and team membership.
- **beads (`bd`)** for the work graph: what is ready, who owns it and what it depends on.

The plan is captured as beads, and agents are dispatched from the ready set. Every orchestration decision is read from beads and ATM, never from separate state files.

## Installation

Install the wheel and then its assets into the repository:

```sh
python -m pip install hexide-bd-lite
atm-bd install hexide-bd-lite
```

The wheel depends on `atm-bd>=0.22.0`.

## Compatibility with atm-bd

hexide-bd runs as a profile of [atm-bd](https://github.com/randlee/atm-bd). A phase selects it with the `profile` line of its phase file, and the standard atm-bd tools work on it unchanged:

| Command | Purpose |
|---|---|
| `atm-bd queues` | Shows the phase's beads, tasks and agent queues |
| `atm-bd cron` | Runs one orchestration tick: reads the current state, lets the profile decide, executes the resulting commands (`--dry-run` prints them) |
| `atm-bd console` | A live dashboard that combines `queues` and `cron` on an interval |

The phase file `.atm-bd/phase-<x>.toml` supplies the team, plugin, hooks and cron to atm-bd. See `plugins/hexide-bd/skills/hexide-bd-planning/references/naming.md` for the shared layout.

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

0.1.0, early. The skills and agents are written. The swarm profile is unwritten and own cron (hxd-jx4) is unwritten; legacy lite scripts exist. See `plugins/hexide-bd/references/scripts-needed.md`.

## License

See [LICENSE](LICENSE).
