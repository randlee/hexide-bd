# Close-hook flows: data, diagrams and tests from one file

Status: design for review (arch-ai, then Rand). No code until Rand approves. Redesign per Rand, 09:38–09:55 PT, 2 Dec 2026. It replaces the #14 and #15 flows.

## Files

| File | What it is |
|---|---|
| `dev-fix-close.yaml` → `dev-fix-close.md` | dev/fix beads: 7 decisions, 25 transitions, 9 outcomes |
| `qa-close.yaml` → `qa-close.md` | QA beads: 7 decisions, 25 transitions, 9 outcomes |
| `flow.md.j2` | the sc-compose template that renders either data file as a Mermaid flowchart |
| `schema.md` | the request: atm-bd-types' `HookRequest` and Evidence, plus the one addition atm-bd-types needs |

Render: `sc-compose render --root . --file flow.md.j2 --var-file <flow>.yaml --var hook_file=<flow>.yaml --output <flow>.md`.

CI (`mermaid` job) parses every rendered diagram and fails the build on a parse error.

## Rand's rules, as they appear in the flows

1. **Outer switch on kind:** decision `route`. `stage:dev`/`stage:fix` go to the dev/fix flow and `stage:qa` to the QA flow. Each file's cross-kind edge points at the other file.
2. **No ownership check:** there is no `BEAD.NOT_YOURS`. `atm task assign` owns that.
3. **No reason text parsing:** evidence is one typed JSON block in the close report, decoded by atm-bd-types. The dev/fix variant is the proposed `fix_evidence()` in `schema.md`.
4. **Typed request:** decision `request` is `HookRequest.parse`. Anything malformed is `REQUEST_INVALID`.
5. **Only Rand's checks, plus routing:**
   - bead closed, else `BEAD_NOT_CLOSED`;
   - inbox clear, else `INBOX_NOT_CLEAR`;
   - next ready bead, which is assigned; else done.

   Gone from the hook:
   - commit, message and path checks (QA's job);
   - QA-check dispatch (cron's job);
   - `partial` handling;
   - template and envelope construction.

Two edges go beyond Rand's list; each needs his yes:
- **Give-back:** `atm task close <bead> refused|cancelled` is the dev handing the bead back. It is accepted as `pass-through` without the closed and inbox checks, because the bead is meant to stay open.
- **Read failures:** a failed read is refused (REQ-ABL-0006), never treated as a pass.

## Tests: one case per edge

The tests live in one pytest module, `plugins/hexide-bd/tests/test_hexide_lite_close_flow.py`, parametrized over both files.

1. **`test_flow_is_well_formed[<file>]`:**
   - Every `to` names a decision, an outcome, or the other file's flow.
   - Each decision has exactly one baseline edge.
   - Every `given` and baseline value is listed in `inputs`, and every input value is used.
   - Every outcome is reached.

   A prototype passes on both files today.
2. **`test_transition[<file>:<edge id>]`:** 50 cases (25 + 25).
   - Facts are the baseline with `given` applied.
   - A fake `Reads` is built from a small table, input value → fake read. This table is the only hand-written part.
   - The test runs `decide(HookRequest.parse(stdin), reads)` and compares the reply to the derived outcome: `result`, the `error` id, and for `assign` the command and bead.
   - The expected outcome is not written in the case. It is the terminal reached from the edge's `to` by following later baseline edges.
   - A cross-kind edge is checked against the other file's baseline outcome.
   - No subprocess, clock, sleep or ordering dependency.
3. **`test_fakes_match_inputs`:** the fake table and the files' `inputs` list the same values.
4. **Diagram checks (CI):**
   - Re-render both diagrams with sc-compose and fail on diff.
   - Parse them with mermaid. Already in CI.

   The re-render step needs a pinned sc-compose in CI, which I'll confirm before the code PR.

The code and diagram can't drift:
- If the code changes, a transition fails.
- If an edge is added, a new case fails until the code follows.
- If a diagram is hand-edited, the re-render diff fails.

## Line estimate (production lines after ruff format, the cap rule)

| Part | Lines |
|---|---|
| Imports, `Reads` protocol and value types | 15 |
| CLI reads: bead and stage, route (stage label + metadata.phase phase file), inbox, next ready + queued | 30 |
| `decide`: request and give-back, bead, route, evidence, closed, inbox, next | 25 |
| Edge: parse stdin, reply | 6 |
| **One script, both kinds** | **~76** |

The kinds differ only in their evidence step:
- QA: `qa_pass()`/`qa_findings()`;
- dev/fix: the proposed `fix_evidence()`.

So one script with an outer switch fits the existing cap of 100 (NFR-HXB-0001). Two separate scripts would come to about 70 each, with the reads duplicated.

## What this replaces

- **#14** (`hexide_task_close_hook.py`, 203 lines): the ownership, reason-regex, commit/path and QA-dispatch logic is retired. Close #14 unmerged once Rand approves.
- **#15** (`hexide-lite-task-close-hook.py`, 100 lines): the base for the new script. It already has the typed request, read failures, BEAD_NOT_CLOSED and INBOX_NOT_CLEAR. It gains the stage switch, the evidence step and next-bead assign (REQ-HXB-0004, PR #16).

## Needs, outside hexide-bd

1. **atm-bd-types:** dev/fix evidence `fix_evidence()` and the `FIX_EVIDENCE` ErrorId. The exact addition is in `schema.md`, for ab-lead via arch-ai.
2. **atm-bd-types PyPI release:** carrying BEAD_NOT_CLOSED and INBOX_NOT_CLEAR (already pending), plus item 1.
