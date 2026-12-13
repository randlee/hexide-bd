# Requirement: Role files and instructions

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0012: Role files and instructions

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- A repository MUST contain exactly one copy of each role file: at `.atm-bd/<profile>/roles/<file>` for a role file one profile provides, or at `.atm-bd/<profile-base>/roles/<file>` for a role file shared through a profile-base.

### Rationale

ANC-146 requires role files to be stored once under their profile or shared profile-base.

### Success Criteria

**Acceptance Criteria:**

- [ ] Inspect the installed role files and verify their count and paths against ANC-146.