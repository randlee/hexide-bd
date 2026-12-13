# Requirement: Profile installation path conflicts

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0011: Profile installation path conflicts

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- `atm-bd lint` MUST report a conflict when two profiles, or a profile and its base, provide a file at the same installed path. (ANC-055)

### Rationale

A file can be provided by both a profile and its base, or by two profiles. (ANC-055)

### Success Criteria

**Acceptance Criteria:**

- [ ] Check that `atm-bd lint` reports a conflict for a file provided at the same installed path by two profiles, and for one provided by a profile and its base. (ANC-055)