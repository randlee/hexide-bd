# sc-runtime hexide case study

Status: collector implemented per REQ-HXB-0006 (docs/hexide-lite/requirements/). Plan: `~/.config/atm/share/sc-ai/sc-runtime-hexide-case-study-plan.md`, approved by Rand at 23:42 on 2 Dec 2026 (Q20). hex-lead owns this folder, the collector and the wave table (plan §7). run-lead runs the waves in sc-runtime.

## Goal

Hexide, run on existing code, should shrink sc-runtime to a baseline that can't easily be optimised further, without losing specified behaviour or performance. The target is 10% fewer sc-lint prod lines, with 20% as a stretch, measured from the baseline (Rand Q19).

## Baseline

- **Baseline** is sc-runtime `develop` at the start of the case study (plan: at or after 8cbfd22). It is written once to `waves/baseline.json` (same schema: `head` sha and `lines` only) on the collector's first run, at wave 0's end, and is never rewritten.
- **Wave 0** is the first work wave (plan §4: records tightening). Like every wave, it is written to `waves/wave-0.json` at its end.
- **History** from 07f57ba (before hexide) to the baseline is reported separately. It is not part of the per-wave table.

## Files

| Path | What it is | Written by |
|---|---|---|
| `waves/wave-<n>.json` | one wave's numbers, schema below | the collector, once per wave at the wave's end |
| `README.md` § Wave table | the per-wave table | the collector, generated from every `waves/*.json` |
| `collect.py` | the collector (REQ-HXB-0006; code after records) | hex-lead |

## Running the collector

Save run-lead's wave-end message as JSON, with `root` (the run's root bead; the
collector reads only it and its descendants, ANC-143), `wave` (integer), `base`, `head`,
`final` (boolean), `prs` (merged PR numbers) and optional `countermetrics`:

```json
{"root": "<run root bead>", "wave": 0, "base": "<start sha>", "head": "<end sha>", "final": false, "prs": [123], "countermetrics": {"bench": "run-lead's result"}}
```

```sh
python3 case-studies/sc-runtime/collect.py wave-end.json --repo /path/to/sc-runtime
```

Run wave 0 first. The collector creates temporary detached Git worktrees at the
message's base and head; it removes them afterward and leaves the source checkout
in place. All counts use **sc-lint 0.8.9**, invoked as
`uvx --from sc-lint==0.8.9 python -m sc_lint.lint_line_counts --json`. The same
pin applies to base, head and the baseline; the baseline reuses wave 0's base
counts. Keep that pin throughout this case study. A line-limit failure with valid
sc-lint counts still yields measurements; a command or JSON error aborts collection.
Prerequisites are Python 3.11+, uvx, Git, bd, and gh authenticated for sc-runtime.

The collector reads all bead statuses, including closed findings/fixes. Dev beads
carry `stage:dev` or `stage:fix` and no `class:` label. QA beads and repeat findings
never count as dev, even with related links to findings. FINAL fix children must
also carry the current wave's label. `fixed` counts distinct findings; two fixes
for one finding count once. `churn_reached_dev` counts distinct dev beads; two churn
links from one dev count once. A wave with no matching beads is an error. A wave
bead with a related link to a finding and neither a `class:` nor a `stage:` label
is an error naming that bead, even when other dev beads are staged.
Repeat-finding and QA links do not trigger that error or count as dev work.

Counting windows for `fixed` and `rejected` are defined separately in the Field sources table below.

Fixture tests (no live commands, clocks or network):

```sh
python3 -m unittest discover -s case-studies/sc-runtime/tests -v
```

## Wave JSON (`waves/wave-<n>.json`)

```json
{
  "wave": 1,
  "base": "<sc-runtime sha at wave start>",
  "head": "<sc-runtime sha at wave end>",
  "final": false,
  "lines": {
    "prod": {"<crate>": 0, "total": 0},
    "test": {"<crate>": 0, "total": 0}
  },
  "findings": {
    "hexide":      {"real-bug": 0, "spec-gap": 0, "simplification": 0, "churn": 0},
    "quality-mgr": {"real-bug": 0, "spec-gap": 0, "simplification": 0, "churn": 0},
    "repeated": 0,
    "blocking": 0,
    "churn_reached_dev": 0,
    "claimed_lines": 0,
    "fixed": 0,
    "rejected": 0
  },
  "prod_drop": {"deleted": 0, "moved_to_test": 0},
  "new_test_lines": 0,
  "prs": [{"number": 0, "merged_sha": "<sha>", "additions": 0, "deletions": 0}],
  "countermetrics": {"bench": null, "integration": null, "records": null, "api_removals": null}
}
```

### Field sources

Every field has exactly one source. The collector reads nothing else. With two sc-lint runs and the bead queries it will likely exceed the plan's ~50 lines; it stays a throwaway script.

| Field | Source |
|---|---|
| `baseline.json` (`head`, `lines`) | written on the collector's first run, when it doesn't exist: `head` is wave 0's `base` from run-lead's wave-end message; `lines` from sc-lint run in a checkout of that sha |
| `root`, `wave`, `base`, `head`, `final` | run-lead's wave-end message |
| `lines.prod`, `lines.test` | `uvx --from sc-lint==0.8.9 python -m sc_lint.lint_line_counts --json` run in a checkout of `head`: each `data.crate_totals[]` entry's `prod` and `test`, keyed by its `crate`, plus their sum as `total` |
| `findings.hexide`, `findings.quality-mgr` | finding beads labelled `wave:<n>`, counted by their `reviewer:hexide\|quality-mgr` label and their `class:real-bug\|spec-gap\|simplification\|churn` label |
| `findings.repeated` | finding beads labelled `repeated` (set at triage when the finding repeats an earlier one) |
| `findings.blocking` | finding beads labelled `blocking` (set by the reviewer) |
| `findings.churn_reached_dev` | dev beads labelled `wave:<n>` and `stage:dev` or `stage:fix`, with no `class:` label, with a `related` link to a finding labelled `class:churn`, from any wave (target 0) |
| `findings.claimed_lines` | sum of `metadata.claimed_lines` on the wave's `class:simplification` findings |
| `findings.fixed` | findings, from any wave, whose fix closed in wave n: a closed dev bead labelled `wave:<n>` and `stage:dev` or `stage:fix`, with no `class:` label, with a `related` link to the finding, or, in the FINAL wave, a closed fix child labelled `wave:<n>` and `stage:dev` or `stage:fix`, with no `class:` label. So wave n's file counts the fixes that landed in wave n (Q25: wave n-1's findings are fixed in wave n). |
| `findings.rejected` | findings labelled `wave:<n>` and `declined` |
| `prod_drop.deleted`, `prod_drop.moved_to_test`, `new_test_lines` | sc-lint `data.files[]` at `base` and at `head`, per file: where prod fall = `max(0, base prod - head prod)` and test rise = `max(0, head test - base test)`, `moved_to_test` sums `min(prod fall, test rise)`; `deleted` is the rest of the prod fall; `new_test_lines` is the rest of the test rise. This is arithmetic on sc-lint output, not a second counter. It is an approximation: a move between files counts as delete plus new test. |
| `prs` | `gh pr view <n> --json number,mergeCommit,additions,deletions` for each PR in run-lead's message |
| `countermetrics` | copied from run-lead's message; `null` when not given. The collector runs no benchmarks or tests. |

`prod_drop` is reported because prod fell 25% between 07f57ba and 8cbfd22 while test rose (plan §2). The table's "removed" column is `prod_drop.deleted`.

## Wave table

Generated between the markers below; the collector replaces only what lies between them.

<!-- wave-table:start -->

| Wave | Head | Prod | Δ prod vs previous wave | Δ prod vs baseline | Test | Real bugs | Spec gaps | Simplif. | Churn | Churn reached dev | Lines claimed / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| baseline | d56ecd78dba2f8e8a04f9fbda4800aa1d81066cf | 16203 | — | 0.0% | 8956 | — | — | — | — | — | — |
| 0 | c61d05ff4741cd83067cf81d4459b47d59d48847 | 17321 | +6.9% | +6.9% | 10749 | 2 | 0 | 0 | 0 | 0 | 0 / 172 |
| 1 | 8608d430f69c78434fe6de13932be9c806a53a42 | 17079 | -1.4% | +5.4% | 10748 | 4 | 1 | 0 | 0 | 0 | 0 / 244 |
| 2 | 3d4a6a018b42dc2dcc5f1b5522ea0d471317c9b9 | 17444 | +2.1% | +7.7% | 10780 | 7 | 0 | 9 | 0 | 0 | 0 / 1418 |
| 3 | 4a7c563346822ad8c9f52f4d0a128ad56a9ee933 | 17743 | +1.7% | +9.5% | 11742 | 32 | 3 | 13 | 1 | 0 | 0 / 242 |
<!-- wave-table:end -->

The table has one row per `waves/*.json`, the baseline first. It shows percentages against the previous wave and the baseline, and the lead's FINAL call reads it (plan §4: no real bugs in the last wave, churn reaching dev at 0, and under 2% net prod reduction).

## Caveats (said up front, plan §2)

- Classification is hexide-arch's at triage, spot-checked by arch-ai. It is not independent evidence.
- The collector is deleted when hexide-bd emits these numbers per wave itself.

## Needs from run-lead (sc-runtime)

1. Finding beads carry `wave:<n>` and `reviewer:hexide|quality-mgr` labels, `blocking` when the reviewer marks it, and `metadata.claimed_lines` on simplifications. After triage each carries one `class:` label, `repeated` when it repeats an earlier finding, and `declined` when rejected.
2. Dev beads, fix beads included, carry `wave:<n>` and `stage:dev` or `stage:fix`, and no `class:` label. Fix beads link to their finding with `bd dep add <fix> <finding> -t related` (ADR-HXB-0001).
3. Any `wave:<n>` bead with a `related` link to a finding needs a role label:
   findings carry `class:`, dev and fix beads `stage:dev` or `stage:fix`, and every
   other bead (decision, docs, QA) a different `stage:` such as `stage:decision`,
   `stage:doc` or `stage:qa`, never `class:`. The collector names unlabelled beads
   as errors.
4. A wave-end message with `base`, `head`, the merged PR numbers and the countermetrics.

## Deferred

The hot-path warning mechanics (plan §5) are still being clarified with Rand; nothing here builds them.
