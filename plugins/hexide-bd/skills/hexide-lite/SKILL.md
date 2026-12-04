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

Lite uses current team devs; swarm uses a fresh dedicated dev per crate. Both follow `../hexide-planning/references/parallel-work.md` rule 2. The lead manually dispatches small lite waves.

## Step 1 — Verify CLI Installation

```bash
for c in bd git atm atm-bd; do command -v "$c" >/dev/null && echo "ok $c" || echo "MISSING $c"; done
bd version # stop if older than 1.3.0
```

For missing CLIs, read `../hexide-swarm/references/installation-and-troubleshooting.md`; stop until available.

## Phase registration and end

Follow phase start, applicability and end in `../hexide-planning/references/start-and-transition.md`. Lite declares no cron.

## Wave

1. **Worktree.** Create the main wave worktree on a new branch from the pushed stack top; record its base commit. Parallel worktrees follow `../hexide-planning/references/parallel-work.md` rule 9.
2. **Beads.**
   - **One feature per crate:** create once under the phase root; retain throughout the phase. Ownership metadata:
     `bd create --id <root>.<short> --type feature -l hexide-lite --title "<crate>" --metadata '{"module":"<crate>","short":"<short>","paths":["crates/<crate>"],"commands":"<CI commands>"}'` then `bd update <root>.<short> --parent <root>`.
     Crate `short`: phase-unique 2–7 lowercase letters matching `^[a-z]{2,7}$`, typically about 5. It names the feature and swarm dev (`<level>-<short>-<prefix>`, e.g. `f-types-agt`).
   - **One or more task beads per crate per wave:** children of its feature, labelled `hexide-lite` and `wave:<n>`; apply `../hexide-planning/references/parallel-work.md` rule 9. Description is the brief (`hexide-swarm references/dev-bead.md`): quoted instruction with time, records, finding sentence and file:line, numbered tasks, signatures only for new public items, sources to copy, report. Metadata: `{"worktree": "<abs path>", "base_commit": "<sha>"}`; the hook reads this and feature metadata.
   - **Ordering:** follow `../hexide-planning/references/parallel-work.md` and its rule 9. Split two-crate findings into per-crate beads joined by an edge.
3. **Dispatch** only `bd ready` beads, at most one active per module (REQ-HXB-0001), following `parallel-work.md` rule 9:
   ```bash
   atm task assign <dev> --task-id <bead> --template .claude/skills/hexide-lite/templates/dev-assignment.xml.j2 --vars <vars.json>
   ```
   Vars: metadata plus `task_id`, `lead`, `retry_limit` (e.g. "10 tries, 1 minute apart"). Independent beads in different modules may use parallel background agents; same-module parallelism requires coordinator rule 9 subtasks (REQ-HXB-0001). Background agents never write beads or ATM. The dev claims and starts its bead and closes subtask children per rule 9.
4. **Close.** Follow the assignment template: commit and push only the module, close the bead, then its ATM task using the installed `hexide-dev` agent's fenced-JSON report. Shared close checks closed status and inbox; no parent walk or next-bead assignment (ADR-ABD-0003). Not reproducible requires test/file evidence instead of a commit; partial reports unfinished tasks to the lead, leaving bead and task open. No sanity bead or per-bead QA. Until hxd-lyl, the legacy hook rejects unpushed commits, missing bead-id/trailer or paths outside `paths`. Shared target versus legacy status: `../hexide-swarm/references/scripts-needed.md`.
5. **Requests** for lower modules go through the lead to the architect. Nobody edits a lower module.
6. **End of dev.** The lead commits unowned workspace root files, `Cargo.lock`, boundaries and CI. The worktree must then be clean and pass CI commands. The lead opens the PR and links its layer into the stack (`sc-gh-stack`).
7. **Then, in parallel:** after all wave work, run one wave-level QA covering each bead against its finding, lint, tests and every task's completion; run a hexide review of touched modules using the `hexide-reviewer` prompt. Findings become beads. Send both results to the architect to plan the next wave.
