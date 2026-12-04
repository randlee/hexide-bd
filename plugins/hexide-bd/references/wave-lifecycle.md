# Wave lifecycle details

Create the main wave worktree from the pushed stack top and record its base. Parallel worktrees and dependency order follow `parallel-work.md` rule 9. Split a two-crate finding into per-crate beads joined by an edge.

Use `dev-bead.md` for each task brief: the timed quoted instruction, records, finding sentence and file:line, numbered tasks, signatures for new public items, sources and report. Record `worktree` and `base_commit` in bead metadata. Crate `short` is unique in the phase, 2–7 lowercase letters matching `^[a-z]{2,7}$` (about 5 typical), and names the dev `<level>-<short>-<prefix>`.

The cron assigns only `bd ready` beads, at most one active per module (REQ-HXB-0001), with `atm task assign <dev> --task-id <bead> --template <plugin-root>/references/dev-assignment.xml.j2 --vars <vars.json>`. Vars include metadata, `task_id`, `lead`, and `retry_limit` (e.g. "10 tries, 1 minute apart"). Cross-module beads may run in parallel; same-module parallelism only via rule 9 subtasks. Background agents never write beads or ATM; the dev claims and starts its bead and closes subtask children per rule 9.

Follow the assignment template: commit and push only the module, close the bead, then close its ATM task with the `hexide-bd-dev` fenced JSON report. Shared close checks bead closure and inbox, not parent chain or next assignment (ADR-ABD-0003). Not reproducible needs test/file evidence instead of a commit; partial reports unfinished tasks to the lead, leaving bead and task open. No sanity bead or per-bead QA. See `scripts-needed.md` for target versus shipped behavior.

Requests for lower modules go to the lead and architect; never edit a lower module (`requests.md`). After dev, the lead commits unowned workspace root files, `Cargo.lock`, boundaries and CI; the worktree must be clean and pass CI before the lead opens the PR and links its layer (`sc-gh-stack`). After all wave work, QA covers each bead against its finding, lint, tests and task completion; `hexide-bd-reviewer` reviews touched modules in parallel. File findings as beads and send both results to the architect for the next wave.
