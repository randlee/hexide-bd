# Requirement: Profile-base declaration

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0014: Profile-base declaration

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- A profile that has a profile-base MUST declare it with `base = "<profile-base>"` in its `profile.toml`. (ANC-116)

### Rationale

ANC-116 specifies how a profile declares its profile-base.

### Success Criteria

**Acceptance Criteria:**

- [ ] For each profile that has a profile-base, inspect its `profile.toml` for a `base` declaration naming that profile-base. (ANC-116)