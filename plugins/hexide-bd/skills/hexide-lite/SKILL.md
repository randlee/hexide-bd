---
name: hexide-lite
version: 0.1.0
description: Lead-run hexide waves on the existing ATM team, with no cron and no spawned roster agents. Multiple beads per module and a main worktree per wave, devs commit their module and close through a hook. Use for a small fix wave or "/hexide-lite".
---

# hexide-lite

Hexide-lite and hexide-swarm use the same orchestration pattern in two staffing modes: lite uses the team's current devs; swarm uses a fresh dedicated dev per crate. The lead dispatches lite by hand for small waves. See `docs/hexide-lite/wave-flow/wave-flow.md` rule 2 for the shared pattern.

## Phase registration and end

At phase start, run `atm-bd start --phase <x>`. It reads `./.atm-bd/phase-<x>.toml` for the team, plugin, hooks and cron; runs the start checks; and calls the plugin's start only after all checks pass. Phase registration follows the plugin's start: each declared task hook is registered for **the phase file's team**, with `--cwd` set to the repository root. A hook registration is keyed by `(team, phase, hook)`; there is no global hook. Each declared cron schedule starts for that team, keyed by `(team, phase, name)`, with the same repository root as its cwd. The current hexide-lite profile declares no cron schedule, so it has none to start.

A phase hook is not applicable unless the task id is a bead in the database of the registered cwd, the bead has a stage: label, and the phase named in the bead's metadata phase has a phase file in that cwd's .atm-bd/. Hooks do not walk the parent chain and never use the caller's current directory.

At phase end, run `atm-bd stop --phase <x>`. It reads the same phase config, disables the phase's hook registrations and ends any cron schedules **for the phase file's team**, then calls the plugin's stop. A phase config names one team; a second team needs its own phase file and its own start and stop (ADR-ABD-0001). Both commands are safe to run twice; restart with start after stop. There is no pause command.

## Wave

1. **Worktree.** Create the wave’s main worktree on a new branch cut from the pushed top of the stack. Record the base commit. For parallel worktrees, see rule 9 in `docs/hexide-lite/wave-flow/wave-flow.md`.
2. **Beads.**
   - **One feature per crate**, created once per phase under the phase root and kept for the whole phase. Its metadata says what the crate owns:
     ```bash
     bd create --id <root>.<short> --type feature -l hexide-lite --title "<crate>" \
       --metadata '{"module": "<crate>", "short": "<short>", "paths": ["crates/<crate>"], "commands": "<CI commands for this crate>"}'
     bd update <root>.<short> --parent <root>
     ```
     `short` is the crate's short name: 2 to 7 lowercase letters (about 5 is typical), unique in the phase, matching `^[a-z]{2,7}$`. It names the feature bead and, in hexide-swarm, the dev agent (`<level>-<short>-<prefix>`, e.g. `f-types-agt`).
   - **Each wave can hold one or more task beads per crate**, children of that crate's feature, labelled `hexide-lite` and `wave:<n>`. Apply rule 9 in `docs/hexide-lite/wave-flow/wave-flow.md`. The description is the brief (`hexide-swarm references/dev-bead.md`): the instruction quoted with its time, records, the finding's sentence and file:line, numbered tasks, signatures for new public items only, sources to copy, and the report. Metadata: `{"worktree": "<abs path>", "base_commit": "<sha>"}`. The hook reads it together with the feature's.
   - **Ordering:**
     - Within a crate, order dependent beads as in wave-flow rule 9.
     - Across crates, `bd dep add <later> <earlier>` where one needs the other's code.
     - A finding that names two crates becomes one bead under each crate's feature, joined by an edge.
3. **Dispatch** beads `bd ready` lists, at most one bead being worked per module (REQ-HXB-0001), following wave-flow rule 9:
   ```bash
   atm task assign <dev> --task-id <bead> --template .claude/skills/hexide-lite/templates/dev-assignment.xml.j2 --vars <vars.json>
   ```
   The vars are the metadata plus `task_id`, `lead`, `retry_limit` (e.g. "10 tries, 1 minute apart") and `hook` (absolute path of `scripts/hexide-close.py`). Independent beads in different modules may run in parallel through background agents; same-module parallelism is only through the coordinator’s rule 9 subtasks (REQ-HXB-0001). A background agent never writes beads or ATM: the dev claims, starts and closes each bead.
4. **Close.** The dev runs `scripts/hexide-close.py`. It refuses unless the bead is the caller's and in progress, the commit is pushed, the message has the bead id and trailer, and every changed path is inside `paths`. `not_reproducible` needs no commit. `partial` closes the task and leaves the bead open for the lead. No sanity bead and no per-bead QA.
5. **Requests** for a lower module go to the lead, who takes them to the architect. Nobody edits a lower module.
6. **End of dev.** The lead commits whatever no module owns: workspace root files, `Cargo.lock`, boundaries, CI. The worktree is then clean and passes CI's commands. The lead opens the PR and links the layer into the stack (`sc-gh-stack`).
7. **Then, in parallel:** run one wave-level QA after all wave work, covering each bead against its finding, lint, tests, and whether each task was done. Also a hexide review of the modules the wave touched, with `hexide-reviewer` as the prompt. Findings are beads. Both results go to the architect, who plans the next wave.

## Not in hexide-lite

No cron, launch or stop step, pool table, per-wave architect teammate, or decision-bead feature; decisions go to the architect by ATM. The close hook does not check the dev's inbox, because reading it would mark messages read. The template's step h asks the dev to clear it.

## Related documents

- [ADR-ABD-0001](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/adr/ADR-ABD-0001.md)
- [REQ-ABD-0001](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0001.md), [REQ-ABD-0002](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0002.md), [REQ-ABD-0003](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0003.md), [REQ-ABD-0004](https://github.com/randlee/atm-bd/blob/1ed78a8/docs/atm-bd/requirements/REQ-ABD-0004.md)
