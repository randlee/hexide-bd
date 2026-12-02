---
name: hexide-lite
version: 0.2.0
description: Lead-run hexide waves on the existing ATM team, with no cron and no spawned roster agents. One bead per module, one shared worktree per wave, devs commit their module and close through a hook. Use for a small fix wave or "/hexide-lite".
---

# hexide-lite

hexide-swarm without its automation: the lead dispatches by hand to the team that already exists. For small waves. The rules are hexide-swarm's (`../hexide-swarm/references/` in this plugin); this file is only what differs.

## Wave

1. **Worktree.** One per wave: a new branch cut from the pushed top of the stack. Record the base commit.
2. **Beads.**
   - **One feature per crate**, created once per phase under the phase root and kept for the whole phase. Its metadata says what the crate owns:
     ```bash
     bd create --id <root>.<short> --type feature -l hexide-lite --title "<crate>" \
       --metadata '{"module": "<crate>", "short": "<short>", "paths": ["crates/<crate>"], "commands": "<CI commands for this crate>"}'
     bd update <root>.<short> --parent <root>
     ```
     `short` is the crate's short name: 2 to 7 lowercase letters (about 5 is typical), unique in the phase, matching `^[a-z]{2,7}$`. It names the feature bead and, in hexide-swarm, the dev agent (`<level>-<short>-<prefix>`, e.g. `f-types-agt`).
   - **Each wave starts with one or more task beads per crate**, children of that crate's feature, labelled `hexide-lite` and `wave:<n>`. The description is the brief (`hexide-swarm references/dev-bead.md`): the instruction quoted with its time, records, the finding's sentence and file:line, numbered tasks, signatures for new public items only, sources to copy, and the report. Metadata: `{"worktree": "<abs path>", "base_commit": "<sha>"}`. The hook reads it together with the feature's.
   - **A QA check bead with every fix bead**, poured with it: a task under the same feature, labelled `hexide-lite`, `qa-check` and `wave:<n>`, assigned to quality-mgr and blocked by the fix bead:
     ```bash
     bd create --type task -l hexide-lite,qa-check,wave:<n> --assignee quality-mgr --parent <root>.<short> \
       --title "check <fix-bead>" --metadata '{"checks": "<fix-bead>", "worktree": "<abs path>", "reviewer": "hexide-review|req-qa", "file": "<finding file>"}'
     bd dep add <check-bead> <fix-bead>
     ```
     `reviewer` is `hexide-review` for a hexide-review finding (the check re-runs the hexide-reviewer prompt scoped to `file`) and `req-qa` for any other finding. When the fix bead closes, the task-close hook assigns the check with the wave worktree's pushed head at that moment, which contains the fix. The check never pins the fix commit: another dev may have pushed on top (sc-agent wave 8, SANITY_STALE).
   - **Ordering:**
     - Within a crate, chain the wave's beads with `bd dep add` so only one is open at a time.
     - Across crates, `bd dep add <later> <earlier>` where one needs the other's code.
     - A finding that names two crates becomes one bead under each crate's feature, joined by an edge.
3. **Dispatch** every bead `bd ready` lists, at most one open bead per module:
   ```bash
   atm task assign <dev> --task-id <bead> --template .claude/skills/hexide-lite/templates/dev-assignment.xml.j2 --vars <vars.json>
   ```
   The vars are the metadata plus `task_id`, `lead`, `retry_limit` (e.g. "10 tries, 1 minute apart") and `hook` (absolute path of `scripts/hexide-close.py`). A dev given several beads may run them in parallel with background agents of a fitting model. A background agent never writes beads or ATM: the dev claims, starts and closes each bead.
4. **Close.** The dev runs `scripts/hexide-close.py`. It refuses unless the bead is the caller's and in progress, the commit is pushed, the message has the bead id and trailer, and every changed path is inside `paths`. `not_reproducible` needs no commit. `partial` closes the task and leaves the bead open for the lead, and its QA check stays blocked. No sanity bead.
5. **Requests** for a lower module go to the lead, who takes them to the architect. Nobody edits a lower module.
6. **End of dev.** The lead commits whatever no module owns: workspace root files, `Cargo.lock`, boundaries, CI. The worktree is then clean and passes CI's commands. The lead opens the PR and links the layer into the stack (`sc-gh-stack`).
7. **Then, in parallel:** light QA by quality-mgr: the wave's QA check beads are closed (`verified at <sha>`, or `failed: <new finding bead>`), plus lint and tests on the final head. Also a hexide review of the modules the wave touched, with `hexide-reviewer` as the prompt. Findings are beads. Both results go to the architect, who plans the next wave.

## Not in hexide-lite

No cron, launch or stop step, pool table, per-wave architect teammate, or decision-bead feature; decisions go to the architect by ATM. The close hook does not check the dev's inbox, because reading it would mark messages read. The template's step h asks the dev to clear it.
