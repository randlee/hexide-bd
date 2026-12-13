# Requirement: Profile layout and shared base

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0017: Profile layout and shared base

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- The hexide-bd distribution MUST provide hexide-bd-lite in `plugins/hexide-bd-lite/`. (ANC-142)

- The hexide-bd distribution MUST provide hexide-bd-swarm in `plugins/hexide-bd-swarm/`. (ANC-142)
- Each profile folder MUST hold its profile’s registry information. (ANC-142)
- The hexide-bd-lite and hexide-bd-swarm profiles MUST share the `hexide-bd` profile-base. (ANC-142)

### Rationale

ANC-142 specifies separate profile folders with registry information and a shared profile-base.

### Success Criteria

**Acceptance Criteria:**

- [ ] Inspect the distribution for both named profile folders and the registry information in each.
- [ ] Inspect both profiles to verify they share the `hexide-bd` profile-base.