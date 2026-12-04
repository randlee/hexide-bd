# Wave lifecycle details

Wave start creates and pushes the stack layer and pours beads as `../skills/hexide-bd/SKILL.md` step 2 specifies. Parallel worktrees and dependency order follow `parallel-work.md` rule 9. Split a two-crate finding into per-crate beads joined by an edge.

Use `dev-bead.md` for each brief, including the finding sentence and file:line. Crate `short` is unique in the phase, 2–7 lowercase letters matching `^[a-z]{2,7}$` (about 5 typical), and names the dev `<level>-<short>-<prefix>`.

The cron assigns only `bd ready` beads, at most one active per module (REQ-HXB-0001), with `atm task assign <dev> --task-id <bead> --template <plugin-root>/references/dev-assignment.xml.j2 --vars <vars.json>`. Vars include metadata, `task_id`, `lead`, and `retry_limit` (e.g. "10 tries, 1 minute apart"). Cross-module beads may run in parallel; same-module parallelism only via rule 9 subtasks. Background agents never write beads or ATM; the dev claims and starts its bead and closes subtask children per rule 9.

Follow `dev-assignment.xml.j2` and `../agents/hexide-bd-dev.md` for commit, close and report. See `scripts-needed.md` for target versus shipped behavior.

Requests for lower modules go to the lead and architect; never edit a lower module (`requests.md`). After dev, the lead commits unowned workspace root files, `Cargo.lock`, boundaries and CI; the worktree must be clean and pass CI before the lead opens the PR for the layer linked at wave start (`sc-gh-stack`). After all wave work, QA covers each bead against its finding, lint, tests and task completion; `hexide-bd-reviewer` reviews touched modules in parallel. File findings as beads and send both results to the architect for the next wave.
