# Requirement: Copy working implementations first; deviate only with proof

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-03  
**Last Updated:** 2026-12-03  
**Owner:** Rand Lee  

---

## REQ-HXB-0007: Copy working implementations first; deviate only with proof

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- A plan bead whose deliverable a working implementation already provides MUST name the source location of that implementation.
- The first commit of a plan bead that names a working implementation MUST copy that implementation.

**MUST NOT statements:**

- A plan bead MUST NOT copy queues, cron or console code from atm-bd-orchestration before an architecture review of that code.
- A reviewer MUST NOT approve a change to copied code that cites no proof of improvement.

### Rationale

Rand Lee, 3 Dec 2026 23:02 PT: "I always say copy and only make changes that are proven to improve." Copying keeps working behaviour; re-deriving from records risks losing it. arch-ai's relay of this rule (3 Dec 2026, 23:02 PT) supplies the proof list (benchmark, fixed defect, fewer lines with the same behaviour) and the rule that plans that re-derive instead of copying are rejected at the plan gate. Owner anchor A6 (Rand Lee, 30 Nov 2026, 11:32 PT, `docs/notes/2026-11-30-owner-statements.md`): "Do not copy the mess from atm-bd without an architecture review first"; as approved in `docs/plans/phase-a/anchor-runs/anchors-owner-approved-21.json` (A6), a copy of queues, cron or console code from atm-bd-orchestration waits for that review. arch-ai (4 Dec 2026, 08:06 PT) approved required adaptation to the target (names, crate paths, APIs), kept minimal, as part of copying rather than a change needing proof.

### Success Criteria

**Acceptance Criteria:**

- [ ] The plan check finds, for each plan bead whose deliverable a working implementation provides, the repository and the path or commit of that implementation in the bead.
- [ ] The bead's first commit contains the named source's code unchanged apart from required adaptation to the target.
- [ ] For queues, cron or console code from atm-bd-orchestration, an architecture review of that code is recorded before the first commit.
- [ ] Each change to copied code merged after that first commit cites a benchmark result, a fixed defect, or a line count with the same behaviour in its review.