# Hexide as an atm-bd profile

Hexide runs on atm-bd as a profile, beside the full orchestration and lite. The `atm-bd` subcommands `queues`, `cron` and `console` must all work for a Hexide phase.

Rules for everything on this page (owner, 30 Nov 2026):

- Simple enough that the lead, the architect and a person understand it.
- State lives in beads. No file tracks state.
- No new config files to manage. The software discovers what it can, including the DAG.
- The cron script is at most 100 lines; legacy lite hook exempt until hxd-lyl.

## Phase file

Use the shared phase-file layout in `../../hexide-planning/references/naming.md` (ADR-ABD-0001). The plugin selects lite or swarm; both install side by side. Discover waves, modules and the DAG from beads, never another config file.

## What is read from beads (decided)

| Question | Answer from |
|---|---|
| What is ready | `bd ready` |
| Is a module busy | a bead in progress under the module's feature (`bd list --parent <feature> --status in_progress`) |
| Who does a bead | its assignee, set at pour |
| What order | the edges |
| Is the phase over | the root bead is closed |

## Agent names (decided)

A dev agent is named `<level>-<short>-<prefix>`: the level, the module's short name, and the project's bead prefix for uniqueness on the host. The owner's example: `f-types-agt` is the fast agent for module `sc-agent-types` in the project whose beads are `agt-`.

- Every module has a short name (`sc-agent-types` is `types`). Where the short name is recorded is not decided; proposal: on the module's feature bead, so it is read from beads like everything else.
- Level is the bead's difficulty, the vocabulary atm-bd already uses: `fast`, `normal`, `hard`. In a name it is one letter: `f`, `n`, `h`.
- The assignee is set at pour, so a bead can only go to the level it was poured for. To have the same agent do another bead, give that bead the same assignee.
- Names carry no wave: waves are separated in time, and every agent is an ATM roster member with an inbox, so the set of names must stay bounded (three per module).
- Names must be unique on the host, and an agent must be findable from its name: the mapping from name to window and pane is part of the launch step. More than four agents in a window is awkward.

At most one agent works in a module at a time.

Reviewer and architect names: `hex-arch-<wave>` is the owner's; a reviewer name is not decided.

## Agent pool

The difficulty-to-model table already exists in atm-bd and is the source of truth; Hexide adds no table of its own:

`plugins/atm-bd-orchestration/skills/atm-beads/scripts/plan_contract.py` in `randlee/atm-bd-orchestration`, `DIFFICULTY_MODELS` (read at `994b312`):

| Difficulty | Model classes |
|---|---|
| `hard` | fable, opus, astra |
| `normal` | terra, opus, sonnet |
| `fast` | luna, haiku |

A roster member's `model` string matches a class when it contains the class name (`model_matches` in the same file). `difficulty_tiers` allows the difficulty and the one tier above it.

Still proposal:

- The harness is chosen at launch to keep the team balanced across the available harnesses. Default 50/50 Claude and Codex (owner); the ratio is changed when an account is low or out of tokens. Where the ratio is set is not decided. The count is of agents running now, not a file.
- A reviewer takes the opposite harness from the dev whose work it checks.

## Agent lifetime (decided)

An agent is launched when it has a ready bead and shut down, with its session stopped, as soon as it has none. The architect is launched per wave and shut down at the wave's final commit.

## Hooks and cron return commands (decided)

The cron function and the hook functions do not run effects themselves. Each returns a list of ATM commands, and ATM runs them.

## Cron (decided: written for Hexide, at most 100 lines)

Each tick, for each ready bead:

1. Skip it if its module is busy.
2. If its assignee has no running agent, pick harness and model from the pool and launch it.
3. Assign: `atm task assign <assignee> --task-id <bead id>`.

Nothing else. No CI, stack or ordering logic.

## Task-close hook

The shared dev/fix hook (ADR-ABD-0003) checks closed status and unread/pending-ack inbox counts, using the registered cwd and bead stage/metadata phase for applicability. No parent-chain walk, next-bead assignment or agent launch/stop. Hexide supplies `verify_dev_evidence`; QA close is a separate design. Dispatch and agent lifetime belong to the lead/cron.

Before closing its last task, the agent files any issue it knows of as a bead for the architect. There is no separate clean-up task.

## Files in the profile

| File | Purpose |
|---|---|
| `profile.toml` | names the cron script and the close hook so the atm-bd cron host finds them |
| cron script | the three steps above |
| close hook | shared validation above |
| `policy.toml` | the profile loader requires it; kept near-empty |
| templates | the assignment message (the brief pointer) and the close messages the loader requires |

None holds state.

Implementation status and manual fallbacks: `scripts-needed.md`.
