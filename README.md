# hexide-bd

Orchestration skills for AI agent teams that follow the [Hexide](https://github.com/randlee/hexide) architecture patterns: hexagonal architecture (ports and adapters) with onion-style layering, flat layers, data over code, errors as values, and one source of truth.

hexide-bd coordinates work through two tools:

- **ATM** for messaging, tasks and team membership.
- **beads (`bd`)** for the work graph: what is ready, who owns it and what it depends on.

The plan is captured as beads, and agents are dispatched from the ready set. Every orchestration decision is read from beads and ATM, never from separate state files.

## Compatibility with atm-bd

hexide-bd runs as a profile of [atm-bd](https://github.com/randlee/atm-bd). A phase selects it with the `profile` line of its phase file, and the standard atm-bd tools work on it unchanged:

| Command | Purpose |
|---|---|
| `atm-bd queues` | Shows the phase's beads, tasks and agent queues |
| `atm-bd cron` | Runs one orchestration tick: reads the current state, lets the profile decide, executes the resulting commands (`--dry-run` prints them) |
| `atm-bd console` | A live dashboard that combines `queues` and `cron` on an interval |

A hexide-bd phase file, `.atm-bd/phase-<x>.toml`, keeps the standard atm-bd fields (`root`, `integration_branch`, `lead`). In place of the default orchestration's `plan` file and `[templates]` table, it has a `profile` line and a `profile_path` line that select the Hexide profile. The plan is read from beads, and the templates ship with the profile.

```toml
profile = "hexide-swarm"            # or "hexide-lite"
profile_path = ".claude/skills/hexide-swarm/profile.toml"
lead = "<lead identity>"
root = "<prefix>-phase-<x>"
integration_branch = "integrate/phase-<x>"
repo = "<owner>/<repo>"
```

## Skills

| Skill | Use it for |
|---|---|
| `hexide-planning` | Producing a phase plan as beads: one feature per module, explicit dependency edges, and mechanical plan checks. One plan serves both orchestration skills |
| `hexide-lite` | Small tasks and phases, or when hands-on control is preferred. It runs on the existing team and spawns no agents. Its cron assigns each ready bead to the teammate it belongs to |
| `hexide-swarm` | Large phases built in waves. One dev agent per module, launched and shut down on demand, a per-wave architect, a Hexide review every wave, and QA scheduled with the wave |

`hexide-lite` and `hexide-swarm` can be installed side by side. Each phase picks one through its phase file. The swarm cron does everything the lite cron does, plus the swarm checks.

## Repository layout

| Path | Contents |
|---|---|
| `plugins/hexide-bd/` | The plugin: skills, agents and tests. Details in [its README](plugins/hexide-bd/README.md) |
| `docs/notes/` | Design notes and owner decisions |

Architecture guidelines and any skill that depends on neither ATM nor beads, for example the deterministic-testing guide, live in the [hexide](https://github.com/randlee/hexide) repository. Documents referenced from there keep the same path here and are pulled in at install time, not copied.

## Status

0.1.0, early. The skills and agents are written. The `hexide-swarm` atm-bd profile (cron script and close hook) and `hexide-lite` are specified but not yet implemented. See `plugins/hexide-bd/skills/hexide-swarm/references/scripts-needed.md`.

## License

See [LICENSE](LICENSE).
