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

- Every formula or role file installed or read by `atm-bd` MUST be under a directory path containing the name of the profile, or of the profile-base, that owns it. (ANC-025 v2)

### Rationale

ANC-146 requires role files to be stored once under their profile or shared profile-base. ANC-025 v2 requires each path to name the profile, or the profile-base, that owns the file.

### Success Criteria

**Acceptance Criteria:**

- [ ] Inspect the installed role files and verify their count and paths against ANC-146.
- [ ] Inspect each installed or read formula and role file and verify that its directory path contains the name of the profile or profile-base that owns it. (ANC-025 v2)
