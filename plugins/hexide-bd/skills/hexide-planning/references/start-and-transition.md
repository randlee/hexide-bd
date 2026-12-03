# The transition from planning to the swarm

The owner's requirement: enough of the plan must reach the trunk that the tools know the work has started and the records are a consistent first draft; after the transition, monitoring and automatic dispatch run without a person.

## Before: wave 0

The wave-0 (scratch) build is written beside planning, on the integration branch. It is the first layer of the phase's stack. It does not wait for the plan and the plan does not wait for it.

## The transition, in order

1. The plan checks exit 0 and no review finding on the plan is open.
2. The plan pull request is completed into the trunk.
3. The trunk is merged into the integration branch, which already holds the wave-0 work.
4. The start signal is given: `/hexide-swarm start`.
5. The planner pours the wave-1 formula: the wave's dev beads, one module per bead, with their edges, and the wave's QA and report beads.
6. Run `atm-bd start --phase <x>`. It reads `./.atm-bd/phase-<x>.toml` for team, plugin, hooks and cron, runs its start checks, and calls the plugin's start only after all pass. After the plugin's start returns, it registers each declared hook and starts each declared cron schedule for the phase file's team, with `--cwd` set to the repository root. Hook registrations are keyed by `(team, phase, hook)` and cron schedules by `(team, phase, name)`; there is no global hook. Profiles that declare no cron have no schedule to start.
7. The planner launches the first architect, `hex-arch-1`, with the start script.

A phase hook is not applicable unless the task id is a bead in the database of the registered cwd, the bead has a stage: label, and the phase named in the bead's metadata phase has a phase file in that cwd's .atm-bd/. Hooks do not walk the parent chain and never use the caller's current directory. After step 7, where the profile has a dispatch cron, `bd ready` returns work and the cron launches and assigns each ready bead's assignee, at most one agent per module.

## Phase end

Run `atm-bd stop --phase <x>`. It reads the same phase config, disables the phase's hooks and ends its cron schedules for the phase file's team, then calls the plugin's stop. A phase config names one team; a second team needs its own phase file and its own start and stop (ADR-ABD-0001). Start and stop are safe to run twice; restart is start after stop, and there is no pause command.

## Record updates after the transition

A record change found during the swarm merges to the trunk first, then is cherry-picked to the top of the stack. Records are never edited on a wave branch.

## What the tools read on the trunk

The phase file (`.atm-bd/phase-<x>.toml`, naming the Hexide profile), the intent, the anchors, the records, and the integration branch. The plan itself is in beads. Nothing else from planning lands on the trunk.

## Status

Steps 5–7 need the pour, per-team registration and architect start, and dispatch needs the Hexide atm-bd profile; all are **not written yet** (`../../hexide-swarm/references/scripts-needed.md`).

## Related documents

- [ADR-ABD-0001](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/adr/ADR-ABD-0001.md)
- [REQ-ABD-0001](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0001.md), [REQ-ABD-0002](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0002.md), [REQ-ABD-0003](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0003.md), [REQ-ABD-0004](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0004.md)
