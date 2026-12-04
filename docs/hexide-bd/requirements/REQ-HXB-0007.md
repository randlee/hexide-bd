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

- A reviewer MUST NOT approve a change to copied code that cites no proof of improvement.

### Rationale

Rand Lee, 3 Dec 2026 23:02 PT: "I always say copy and only make changes that are proven to improve." Copying keeps working behaviour; re-deriving from records risks losing it. Plans that re-derive instead of copying are rejected at the plan gate.

### Success Criteria

**Acceptance Criteria:**

- [ ] The plan check finds, for each plan bead whose deliverable a working implementation provides, the repository and the path or commit of that implementation in the bead.
- [ ] The bead's first commit contains the named source's code unchanged.
- [ ] Each change to copied code merged after that first commit cites a benchmark result, a fixed defect, or a line count with the same behaviour in its review.