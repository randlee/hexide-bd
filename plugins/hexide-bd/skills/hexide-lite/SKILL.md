---
name: hexide-lite
version: 0.1.1
description: Lead-run hexide waves on the existing ATM team, with no cron and no spawned roster agents. Multiple beads per module and a main worktree per wave, devs commit their module and close through a hook. Use for a small fix wave or "/hexide-lite".
requires:
  cli:
    - name: bd
      minimum_version: 1.3.0
    - name: git
    - name: atm
    - name: atm-bd
---

# hexide-lite

Hexide-lite and hexide-swarm use the same orchestration pattern in two staffing modes: lite uses the team's current devs; swarm uses a fresh dedicated dev per crate. The lead dispatches lite by hand for small waves. See `../hexide-planning/references/parallel-work.md` rule 2 for the shared pattern.

## Step 1 — Verify CLI Installation

```bash
for c in bd git atm atm-bd; do
  command -v "$c" >/dev/null && continue
  for d in "$HOME/.local/bin" "$HOME/.cargo/bin" /opt/homebrew/bin /usr/local/bin; do
    [ -x "$d/$c" ] && export PATH="$d:$PATH" && break
  done
  command -v "$c" >/dev/null || { echo "MISSING $c: read references/installation-and-troubleshooting.md"; exit 1; }
done
bd version # stop if older than 1.3.0
```

If a CLI is missing, read `references/installation-and-troubleshooting.md`; stop until it is available.

## Phase registration and end

Follow phase start, applicability and end in `../hexide-planning/references/start-and-transition.md`. The current lite profile declares no cron.

## Wave

1. **Worktree.** Create the wave’s main worktree on a new branch cut from the pushed top of the stack. Record the base commit. For parallel worktrees, see rule 9 in `../hexide-planning/references/parallel-work.md`.
2. **Beads.**
   - **One feature per crate**, created once per phase under the phase root and kept for the whole phase. Its metadata says what the crate owns:
     Create it with `bd create --id <root>.<short> --type feature -l hexide-lite --title "<crate>" --metadata '{"module":"<crate>","short":"<short>","paths":["crates/<crate>"],"commands":"<CI commands>"}'` and `bd update <root>.<short> --parent <root>`.
     `short` is the crate's short name: 2 to 7 lowercase letters (about 5 is typical), unique in the phase, matching `^[a-z]{2,7}$`. It names the feature bead and, in hexide-swarm, the dev agent (`<level>-<short>-<prefix>`, e.g. `f-types-agt`).
   - **Each wave can hold one or more task beads per crate**, children of that crate's feature, labelled `hexide-lite` and `wave:<n>`. Apply rule 9 in `../hexide-planning/references/parallel-work.md`. The description is the brief (`hexide-swarm references/dev-bead.md`): the instruction quoted with its time, records, the finding's sentence and file:line, numbered tasks, signatures for new public items only, sources to copy, and the report. Metadata: `{"worktree": "<abs path>", "base_commit": "<sha>"}`. The hook reads it together with the feature's.
   - **Ordering:** follow wave-flow rule 9 and `../hexide-planning/references/parallel-work.md`; split findings that name two crates into one bead per crate, joined by an edge.
3. **Dispatch** beads `bd ready` lists, at most one bead being worked per module (REQ-HXB-0001), following wave-flow rule 9:
   ```bash
   atm task assign <dev> --task-id <bead> --template .claude/skills/hexide-lite/templates/dev-assignment.xml.j2 --vars <vars.json>
   ```
   The vars are the metadata plus `task_id`, `lead`, `retry_limit` (e.g. "10 tries, 1 minute apart"). Independent beads in different modules may run in parallel through background agents; same-module parallelism is only through the coordinator’s rule 9 subtasks (REQ-HXB-0001). A background agent never writes beads or ATM: the dev claims and starts its own bead and closes its subtask children as in rule 9.
4. **Close.** Follow the assignment template: commit and push only the module, close the bead, then close its ATM task with the fenced-JSON report in `../../agents/hexide-dev.md`. The shared close design checks closed status and inbox; no parent walk or next-bead assignment (ADR-ABD-0003). Not reproducible needs test/file evidence, not a commit; partial reports unfinished tasks to the lead. No sanity bead or per-bead QA. Legacy helper status: `../hexide-swarm/references/scripts-needed.md`.
5. **Requests** for a lower module go to the lead, who takes them to the architect. Nobody edits a lower module.
6. **End of dev.** The lead commits whatever no module owns: workspace root files, `Cargo.lock`, boundaries, CI. The worktree is then clean and passes CI's commands. The lead opens the PR and links the layer into the stack (`sc-gh-stack`).
7. **Then, in parallel:** run one wave-level QA after all wave work, covering each bead against its finding, lint, tests, and whether each task was done. Also a hexide review of the modules the wave touched, with `hexide-reviewer` as the prompt. Findings are beads. Both results go to the architect, who plans the next wave.
