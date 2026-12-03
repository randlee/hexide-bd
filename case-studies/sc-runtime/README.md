# sc-runtime hexide case study

Status: design for review. No code until this and its record (REQ-HXB-0006, docs/hexide-lite/requirements/) are approved. Plan: `~/.config/atm/share/sc-ai/sc-runtime-hexide-case-study-plan.md`, approved by Rand at 23:42 on 2 Dec 2026 (Q20). hex-lead owns this folder, the collector and the wave table (plan §7). run-lead runs the waves in sc-runtime.

## Goal

Hexide, run on existing code, should shrink sc-runtime to a baseline that can't easily be optimised further, without losing specified behaviour or performance. The target is 10% fewer sc-lint prod lines, with 20% as a stretch, measured from wave 0 (Rand Q19).

## Baseline

- **Wave 0** is sc-runtime `develop` at the start of the case study (plan: at or after 8cbfd22). Its sha is fixed in `waves/wave-0.json` when run-lead starts wave 0, and is never changed afterwards.
- **History** from 07f57ba (before hexide) to wave 0 is reported separately. It is not part of the per-wave table.

## Files

| Path | What it is | Written by |
|---|---|---|
| `waves/wave-<n>.json` | one wave's numbers, schema below | the collector, once per wave at the wave's end |
| `README.md` § Wave table | the per-wave table | the collector, generated from every `waves/*.json` |
| `collect.py` | the collector (REQ-HXB-0006; code after records) | hex-lead |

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
  "countermetrics": {"bench": null, "integration": null, "records": null, "api_removals": []}
}
```

- **`lines`:** from `python -m sc_lint.lint_line_counts --json` at `head`, using `data.crate_totals[].prod` and `.test`. No other counter is used.
- **`findings`:** each finding has exactly one class, set by hexide-arch at triage as a bead label `class:real-bug|spec-gap|simplification|churn`. The collector counts the labels on the wave's finding beads.
  - The review JSON (`agents/hexide-reviewer.md`) gives only `finding_beads` and severity counts, with no class, so it is used for the bead ids.
  - `churn_reached_dev` counts dev beads whose `related` link points to a finding labelled `class:churn` (target 0).
- **`prod_drop`:** this splits the prod change into lines deleted and lines moved into test scope, per file, between `base` and `head`. It is reported because prod fell 25% between 07f57ba and 8cbfd22 while test rose (plan §2).
- **`prs`:** from `gh pr view <n> --json number,mergeCommit,additions,deletions`, for every sc-runtime PR merged in the wave.
- **`countermetrics`:** copied from run-lead's wave report. The collector does not run benchmarks or tests; `null` means not reported.

## Wave table (generated)

| Wave | Head | Prod | Δ prod vs wave 0 | Test | Real bugs | Spec gaps | Simplif. | Churn | Churn reached dev | Lines claimed / removed |
|---|---|---|---|---|---|---|---|---|---|---|

The table has one row per `waves/*.json`. It shows a percentage against wave 0, and the lead's FINAL call reads it (plan §4: no real bugs in the last wave, churn reaching dev at 0, and under 2% net prod reduction).

## Caveats (said up front, plan §2)

- Classification is hexide-arch's at triage, spot-checked by arch-ai. It is not independent evidence.
- The collector is deleted when hexide-bd emits these numbers per wave itself.

## Needs from run-lead (sc-runtime)

1. Finding beads carry a `wave:<n>` label and, after triage, one `class:` label.
2. Fix beads link to their finding with `bd dep add <fix> <finding> -t related` (ADR-HXB-0001).
3. A wave-end message with `base`, `head`, the merged PR numbers and the countermetrics.

## Deferred

The hot-path warning mechanics (plan §5) are still being clarified with Rand; nothing here builds them.
