# Requirement: sc-runtime case-study wave collector

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-02  
**Last Updated:** 2026-12-02  
**Owner:** Rand Lee  

---

## REQ-HXB-0006: sc-runtime case-study wave collector

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- The collector MUST write the wave file of wave n to `case-studies/sc-runtime/waves/wave-<n>.json`.
- The collector MUST set each `lines.prod` count to the `data.crate_totals` prod value that `python -m sc_lint.lint_line_counts --json` prints for the head sha.
- The collector MUST set each `lines.test` count to the `data.crate_totals` test value that `python -m sc_lint.lint_line_counts --json` prints for the head sha.
- The collector MUST set each per-class finding count to the number of the wave's finding beads that carry that class's `class:` label.
- The collector MUST set `churn_reached_dev` to the number of dev beads with a `related` link to a finding bead labelled `class:churn`.
- The collector MUST take each `prs` entry only from the output of `gh pr view <n> --json number,mergeCommit,additions,deletions`.
- The collector MUST regenerate the wave table from every file in `case-studies/sc-runtime/waves/`.
- Each `countermetrics` value the collector writes MUST equal the value run-lead's wave report gives for it, taken as null when the report omits it.

**MUST NOT statements:**

- The collector MUST NOT rewrite `case-studies/sc-runtime/waves/wave-0.json` once that file exists.

### Rationale

The approved case-study plan (§2) makes finding quality the primary metric and sc-lint prod lines the secondary metric, counted with no hand-rolled counter, so each wave's numbers must come from one fixed source each. The README fixes wave 0 as the baseline every later wave is compared against, so its file is written once. The collector does not run benchmarks or tests because run-lead owns those runs and reports their results.

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the collector with fixture outputs for sc-lint, bd and gh and observes a `wave-<n>.json` holding every field of the README schema.
- [ ] A test gives sc-lint fixture output and observes that the `lines` prod and test counts equal its `data.crate_totals` prod and test values.
- [ ] A test gives finding-bead fixtures with `class:` labels and observes one count per class equal to the labelled beads.
- [ ] A test gives dev-bead fixtures with `related` links and observes `churn_reached_dev` equal to the dev beads linked to a `class:churn` finding bead.
- [ ] A test gives `gh pr view` fixture output and observes `prs` entries holding its number, merge commit sha, additions and deletions.
- [ ] A test gives fixture files for waves 0 to 2 and observes a wave table with three rows whose Δ prod vs wave 0 values match the fixtures.
- [ ] A test gives a wave report fixture missing a countermetric and observes null for it, and observes that no benchmark or test command was invoked.
- [ ] A test runs the collector for wave 0 when `wave-0.json` exists and observes the file unchanged.
- [ ] Every test uses fixture command outputs, with no network access and no clock read.

### Dependencies

**Related:**

- ADR-HXB-0001

### Implementation Notes

The plan approved by Rand Lee at 23:42 PT on 2 Dec 2026 (`~/.config/atm/share/sc-ai/sc-runtime-hexide-case-study-plan.md`, assignment relayed by arch-ai in message 01M8XDNKD83YX9AP428EBH2NF9) says in §2: "Size metric (secondary): sc-lint `prod` lines (comments and blanks skipped, test scope excluded), per crate, from `python -m sc_lint.lint_line_counts --json`. No hand-rolled counters." and in §3: "One JSON per wave in `hexide-bd/case-studies/sc-runtime/waves/wave-<n>.json` (base sha, head sha, the numbers above), plus one generated table in the case-study README. A ~50-line collector script wraps sc-lint `--json`, the review JSON and `gh pr view`." and "Deletion: the collector is deleted when hexide-bd emits these numbers per wave itself."

### Related Documents

- ADR-HXB-0001: the wave loop whose waves this collector measures; fix beads link to findings with `related` links.
- `case-studies/sc-runtime/README.md`: the wave JSON schema and wave table this collector writes.