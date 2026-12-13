# Requirement: Profile-base installation location and copies

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0009: Profile-base installation location and copies

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- When `atm-bd install` installs a profile that declares a profile-base, it MUST install that profile-base's formula and template files under `.atm-bd/<profile-base>/`, not `.atm-bd/<profile>/`.
- After `atm-bd install` has installed two profiles that declare the same profile-base, the repository MUST contain exactly one copy of each formula and template file that the profile-base provides.

### Rationale

The profiles share formula and template files through their profile-base (ANC-054, ANC-058, ANC-059).

### Success Criteria

**Acceptance Criteria:**

- [ ] Install a profile that declares a profile-base; check that its base formula and template files are under `.atm-bd/<profile-base>/` and not under `.atm-bd/<profile>/` (ANC-054, ANC-058).
- [ ] Install both profiles sharing a profile-base; count copies of each base formula and template file in the repository (ANC-059).