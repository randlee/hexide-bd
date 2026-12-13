# Requirement: Role and formula file locations

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0012: Role and formula file locations

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- A repository MUST contain exactly one copy of each role file: at `.atm-bd/<profile>/roles/<file>` for a role file one profile provides, or at `.atm-bd/<profile-base>/roles/<file>` for a role file shared through a profile-base.

- Every formula or role file installed or read by `atm-bd` that is owned by one profile MUST be under a directory path containing that profile’s name. (ANC-025)
- Every role or formula file shared by profiles through a profile-base MUST be under a directory path containing that profile-base’s name. (file-reorg-plan.md:139, ANC-054)

### Rationale

ANC-146 requires role files to be stored once under their profile or shared profile-base. ANC-025 requires paths to name the owning profile. Shared roles and formulas are placed under the profile-base (file-reorg-plan.md:139, ANC-054).

### Success Criteria

**Acceptance Criteria:**

- [ ] Inspect the installed role files and verify their count and paths against ANC-146.
- [ ] Inspect each installed or read formula and role file owned by one profile and verify that its directory path contains that profile’s name. (ANC-025)
- [ ] Inspect each role and formula shared through a profile-base and verify that its directory path contains the profile-base’s name. (file-reorg-plan.md:139, ANC-054)
