# Close-hook flow: data, diagram and tests from one file

Status: design for review (arch-ai, then Rand). No code yet. Asked by Rand 08:59 PT, 2 Dec 2026.

## Files

| File | What it is |
|---|---|
| `task-close-hook.yaml` | PR #15's hook (`hexide-lite-task-close-hook.py`) as data: 7 decisions, 20 transitions, 6 outcomes |
| `qa-close-hook.yaml` | PR #14's hook (`hexide_task_close_hook.py`) as data: 9 decisions, 40 transitions, 12 outcomes |
| `flow.md.j2` | sc-compose template that renders either data file as a Mermaid flowchart |
| `task-close-hook.md`, `qa-close-hook.md` | the rendered diagrams (generated; never edited by hand) |

Render: `sc-compose render --root . --file flow.md.j2 --var-file <hook>.yaml --var hook_file=<hook>.yaml --output <hook>.md`.

## Shape of a data file

- `inputs`: each read the hook makes and the values it can take. These are the only things a test fakes.
- `baseline`: one value per input. Together they lead to the accepted close.
- `decisions`: in the order the hook takes them. Each has edges, and **each edge is one transition and one test case**:
  - `given` overrides the baseline;
  - `to` is the next decision or an outcome;
  - exactly one edge per decision is marked `baseline`.
- `outcomes`: terminal replies: result plus error id (#15) or message prefix (#14), or the actions (#14).

A case's expected outcome is derived, not written: start at the edge's `to`, then follow each later decision's baseline edge until an outcome. A case cannot assert something the diagram doesn't show.

## How the tests are driven

One pytest module per hook, `plugins/hexide-bd/tests/test_<hook>_flow.py`. Each has three tests.

1. **`test_flow_is_well_formed`**: checks the data file itself.
   - Every `to` names a decision or an outcome.
   - Every decision has exactly one baseline edge.
   - Every `given` and baseline value is listed in `inputs`.
   - Every outcome is reached by at least one case.
   - A prototype of this check passes on both files today.
2. **`test_transition[<edge id>]`**: runs once per edge, through `pytest.mark.parametrize` over the file, so adding an edge adds a case.
   - Facts are the baseline with `given` applied.
   - Each input value maps to a fake read result in a small table in the test module. This table is the only hand-written part.
     - #15: a fake `Reads` (the existing pattern).
     - #14: monkeypatched `run`, `show` and `phase_file` with canned output (the existing pattern).
   - The test runs the hook and compares its reply with the derived outcome.
     - `result` always.
     - The `error` id for #15.
     - The message prefix for #14.
     - The action list for #14: commands and, for an assign, the template (dev-assignment or qa-check) and the head.
   - No subprocess, clock, sleep or ordering dependency.
3. **`test_fakes_match_inputs`**: the fake table and the file's `inputs` must list the same values. A value added to the data without a fake fails, and so does a fake whose value isn't in the data.

**Diagram freshness (CI):** re-render both diagrams with sc-compose and fail on any diff, with `git diff --exit-code` or `sc-compose verify`. Then the published diagram is always the data file. This needs sc-compose in CI, from its release binary; I'll confirm a pinned install exists before the PR.

### Why the code and diagram can't drift

- Code changes behaviour → a transition case fails.
- Data changes (new edge or outcome) → a new case runs against unchanged code and fails until the code follows.
- Diagram hand-edited → the CI re-render diff fails.
- Code adds a branch that no edge describes → not caught by the data alone. Two backstops:
  - QA's existing "no undocumented behaviour" check.
  - **Option, for Rand:** the hook returns the id of the decision that decided, as an internal field the tests read. Then a case must reach its outcome by the edge it names, not by some other route. The cost is about 3 production lines per hook.

## The existing tests

The current tests become redundant: #15's 19 tests and #14's 15. Every row maps to an edge here:
- #15's rows 1–8 and 13–16 map to edges in `task-close-hook.yaml`.
- The size cap stays a separate test.
- #14's tests map to `status.*`, `kind.*`, `dispatch.*` and `mine.root`.

They are replaced by the three tests above when the code PRs land.

## Points for the reviewers

1. **"Else clean up and shut down" (Rand's example):** neither hook stops agents. REQ-HXB-0005 says no reply launches or stops an agent, and hexide-lite has no stop step (SKILL.md, "Not in hexide-lite"). Where nothing is next, the diagrams show `pass-through` (#15) or `handled` with only `task.close` (#14). If Rand wants a shutdown, REQ-HXB-0005 must change first.
2. **Two hooks for one event:** #14 and #15 both handle hexide-lite's `task.close`. Only one should be registered per phase. Which one ships, or whether #15 grows into #14's behaviour, is arch-ai's call.
3. **#15 has no next-bead assign:** REQ-HXB-0004 (PR #16) asks for it. The `accepted` outcome notes that it isn't in this hook yet.
4. **#14 refusal ids:** #14 refuses with message strings (`BEAD.OPEN`, `COMMIT.*`), not atm-bd ErrorIds. #15 uses `BEAD_NOT_CLOSED` and `INBOX_NOT_CLEAR`. If #14 survives, its refusals should move to ErrorIds.
