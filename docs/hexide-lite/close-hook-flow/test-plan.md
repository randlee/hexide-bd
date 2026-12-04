# Dev/fix close-hook flow: data, diagram and tests from one file

Status: LOCKED by Rand, 14:52 PT, 2 Dec 2026 (`~/.config/atm/share/atm-bd/task-close-hook-dev.html`). Records (ADR with this mermaid, REQ per edge, each pointing to its code with a sitr query) come next via req-author; code after the records. QA close is a separate design; `qa-close.yaml`/`.md` stay here, unchanged, for Rand to compare against his earlier spec.

## Files

| File | What it is |
|---|---|
| `dev-fix-close.yaml` -> `dev-fix-close.md` | dev/fix beads: 9 decisions, 31 transitions, 10 outcomes |
| `flow.md.j2` | the sc-compose template that renders the data file as a Mermaid flowchart |
| `schema.md` | the request: atm-bd-types' `HookRequest` and `FixEvidence` |

Render: `sc-compose render --root . --file flow.md.j2 --var-file dev-fix-close.yaml --var hook_file=dev-fix-close.yaml --output dev-fix-close.md`.

CI (`mermaid` job) parses the rendered diagram and fails the build on a parse error.

## The locked flow

1. One shared hook in atm_bd; the plugin supplies only `PhaseProfile.verify_dev_evidence(req, bead) -> Refusal | None` (hexide: the fix sha; lite: sha plus layer evidence). hexide-lite and hexide-swarm differ only there.
2. Switch on `task_op.outcome`:
   - **completed:** one `{"fixed": "<sha>"}` block, then plugin verify, then bead closed (`BEAD_NOT_CLOSED` otherwise, any other state), then inbox clear (`INBOX_NOT_CLEAR`), then accept.
   - **refused / cancelled:** if the caller still holds the claim (in_progress or hooked, assignee = caller), refuse with `BEAD_STILL_CLAIMED` (proposed) and the remedy `bd update <id> --status open`; otherwise accept. The assignee is kept; the lead may reassign.
3. `{"not_reproducible": ...}` is valid dev/fix evidence (Rand 15:01): the bead closes, the QA bead opens, and quality-mgr decides.
4. No ownership check at close, no next-bead assign. Accept is `handled` with `[task.close, cron.trigger]` (needs atm-core 1.6.7+); cron assigns the next bead.
5. Not on the locked page, kept here: `REQUEST_INVALID`, not-applicable (not this repo's bead, no phase file, or a QA bead), and read failures refused (REQ-ABL-0006). Confirmation asked of arch-ai.

## Tests: one case per edge

The tests live in one pytest module, `plugins/hexide-bd/tests/test_hexide_lite_close_flow.py`, over `dev-fix-close.yaml`.

1. **`test_flow_is_well_formed[<file>]`:**
   - Each decision has exactly one baseline edge.
   - Every `given` and baseline value is listed in `inputs`, and every input value is used.
   - Every outcome is reached.

   A prototype passes on both files today.
2. **`test_transition[<file>:<edge id>]`:** 31 cases.
   - Facts are the baseline with `given` applied.
   - A fake `Reads` is built from a small table, input value → fake read. This table is the only hand-written part.
   - The test runs `decide(HookRequest.parse(stdin), reads)` and compares the reply to the derived outcome: `result`, the `error` id, and for `assign` the command and bead.
   - The expected outcome is not written in the case. It is the terminal reached from the edge's `to` by following later baseline edges.
   - No subprocess, clock, sleep or ordering dependency.
3. **`test_fakes_match_inputs`:** the fake table and the file's `inputs` list the same values.
4. **Diagram checks (CI):**
   - Re-render the diagram with sc-compose and fail on diff.
   - Parse it with mermaid. Already in CI.

   The re-render step needs a pinned sc-compose in CI, which I'll confirm before the code PR.

The code and diagram can't drift:
- If the code changes, a transition fails.
- If an edge is added, a new case fails until the code follows.
- If a diagram is hand-edited, the re-render diff fails.

## Line estimate

Shared hook in atm_bd (ab-lead, #1029); hexide's part is `verify_dev_evidence` only, a few lines. The estimate for the shared function belongs to the atm-bd records.
