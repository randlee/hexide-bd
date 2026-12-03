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
- The collector MUST write `case-studies/sc-runtime/waves/baseline.json` when that file does not exist.
- The collector MUST set each wave file field from the source that the Field sources table in `case-studies/sc-runtime/README.md` names for that field.
- The collector MUST regenerate the wave table from every file in `case-studies/sc-runtime/waves/`.

**MUST NOT statements:**

- The collector MUST NOT rewrite `case-studies/sc-runtime/waves/baseline.json` once that file exists.

### Rationale

The approved case-study plan (§2) makes finding quality the primary metric and sc-lint prod lines the secondary metric, counted with no hand-rolled counter, so each wave file field comes from the one source the README names for it. The README fixes the baseline that every wave is compared against, so `baseline.json` is written once.

### Success Criteria

**Acceptance Criteria:**

- [ ] A golden-fixture test gives the collector fixture command outputs and bead JSON and observes that the wave file and wave table it writes equal the expected fixtures, with no network access and no clock read.
- [ ] A test runs the collector when `baseline.json` does not exist and observes `baseline.json` written with the `head` and `lines` the Field sources table names.
- [ ] A test runs the collector when `baseline.json` exists and observes the file unchanged.
- [ ] The golden-fixture test observes that the collector runs no benchmark or test command.

### Dependencies

**Related:**

- ADR-HXB-0001

### Implementation Notes

Source: the case-study plan at `~/.config/atm/share/sc-ai/sc-runtime-hexide-case-study-plan.md` §2-3, approved by Rand Lee at 23:42 PT on 2 Dec 2026, with the assignment relayed by arch-ai in message 01M8XDNKD83YX9AP428EBH2NF9.

### Related Documents

- ADR-HXB-0001: the wave loop whose waves this collector measures.
- `case-studies/sc-runtime/README.md`: the wave JSON format, Field sources table and wave table this collector writes.