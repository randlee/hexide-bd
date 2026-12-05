# Wave lifecycle details

Pour waves early; start and push the layer per `../skills/hexide-bd/SKILL.md` step 2. Parallel work follows `parallel-work.md` rule 9. Split two-crate findings into per-crate beads with an edge.

Use `dev-bead.md` for briefs, including finding and file:line. Phase-unique crate `short` matches `^[a-z]{2,7}$` (about 5 typical); dev names use `<level>-<short>-<prefix>`.

The cron assigns only current-wave `bd ready` beads (ADR-HXB-0001; dispatch policy: REQ-HXB-0001), with `atm task assign <dev> --task-id <bead> --template <plugin-root>/references/dev-assignment.xml.j2 --vars <vars.json>`. Vars include metadata, `task_id`, `phase_lead`, and `retry_limit` (e.g. "10 tries, 1 minute apart"). Background agents never write beads or ATM; the dev claims and starts its bead and closes subtask children per rule 9.

Commit, close and report per `dev-assignment.xml.j2` and `../agents/hexide-bd-dev.md`; status: `scripts-needed.md`.

Requests for lower modules go to the lead and architect; never edit a lower module (`requests.md`). After dev, the lead commits unowned workspace root files, `Cargo.lock`, boundaries and CI; the worktree must be clean and pass CI before the lead opens and links the layer’s PR (`sc-gh-stack`). After all wave work, freeze per ADR-HXB-0001. At freeze, cut wave N+1 stacked on the frozen head and dispatch it at once: devs never wait on CI or reviews, and every available dev works whenever a ready bead exists.

Wave end, in parallel on the frozen head:
- `hexide-bd-reviewer`, in the mode the phase sets for the wave (`--aggressive` early waves, `--normal` middle, `--conservative` final), with `reduce` = the phase's largest crates; it reports lines removable per crate.
- quality-mgr with its usual roster. It runs the ceremony screen on its findings before reporting and drops ceremony findings; its final report includes the blastr results.

`hexide-bd-architect` triages all findings, consolidates duplicates, rejects anything no record, PRD line or real defect requires (findings that add code included), and pours fix beads into wave N+1. A frozen wave is never reopened: every fix, a red CI included, is a wave N+1 bead.

## Planning and workspace rules

- The phase plan includes every removal from existing hexide review results that applies to the phase's crates; review results become beads, never only report files.
- Main checkouts stay on `develop`, up to date. All branch work happens in worktrees; a reviewer works in a worktree at the commit under review.
- Agents and skills are installed into every harness folder (`.claude`, `.codex`, `.cursor`).

## Phase landing

After a clean FINAL/fix-only wave, pour LandStack blocked by that wave, phase review blocked by LandStack, post-mortem blocked by review, and LandPhase blocked by review and post-mortem. Lead executes LandStack (`gh stack merge` to `integrate/phase-<x>`), then conservative phase review. Lead assigns quality-mgr the post-mortem. Fix findings on integration; block LandPhase on conservative re-review. After review and post-mortem close, lead executes LandPhase (integration to plan base, `develop` by default).
