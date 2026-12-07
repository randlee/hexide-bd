# Wave lifecycle details

Pour waves early; start and push the layer per `../skills/hexide-bd/SKILL.md` step 2. Parallel work follows `parallel-work.md` rule 9. Split two-crate findings into per-crate beads with an edge.

Use `dev-bead.md` for briefs, including finding and file:line. Phase-unique crate `short` matches `^[a-z]{2,7}$` (about 5 typical); dev names use `<level>-<short>-<prefix>`.

The lead closes finished parent beads bottom-up, then assigns `bd ready` beads (ADR-HXB-0001; dispatch policy: REQ-HXB-0001), with `atm task assign <dev> --task-id <bead> --template <plugin-root>/references/dev-assignment.xml.j2 --vars <vars.json>`. Vars include metadata, `task_id`, `phase_lead`, and `retry_limit` (e.g. "10 tries, 1 minute apart"). Background agents never write beads or ATM; the dev claims and starts its bead and closes subtask children per rule 9.

Commit, close and report per `dev-assignment.xml.j2` and `../agents/hexide-bd-dev.md`; status: `scripts-needed.md`.

Requests for lower modules go to the lead and architect; never edit a lower module (`requests.md`). After dev, the lead commits unowned workspace root files, `Cargo.lock`, boundaries and CI; the lead opens and links the layer PR from a clean worktree (`sc-gh-stack`); freeze without waiting for CI; red CI becomes a wave N+1 bead. QA covers each bead against its finding, lint, tests and task completion; `hexide-bd-reviewer` reviews touched modules in parallel. File findings as beads and send both results to the architect for the next wave. After triage the lead PRs the wave's hexide-review report (`hexide_wave_report`); it blocks the wave's closure and, for the last wave, LandStack, never the next wave's dev.

## Phase landing

After a clean final wave, the lead lands the stack, then opens a PR to `develop` or the selected base. QA performs the phase-end review, quality-mgr performs the post-mortem once, and the architect performs the final review. The architect then writes the phase hexide report (`hexide_post_mortem`, `architect-post-mortem-assignment.xml.j2`); LandPhase waits on it. Fix findings on integration and complete re-review. The lead completes the base PR, then runs `atm-bd stop --phase <x>` from the repository root. The phase-end beads are attached at plan time with `hexide-phase-end.formula.toml.j2`; add any discovered fixes as blockers of re-review.
