# Requirement: Profile-base writes and coordinated upgrades

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0010: Profile-base writes and coordinated upgrades

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- On every profile upgrade, the profile-base MUST be written to `.atm-bd/<base>/`. (ANC-117)
**MUST statements:**

- When a profile sharing a profile-base is requested to upgrade, the upgrade MUST be refused if every profile sharing that profile-base is not upgraded together. (ANC-118)

### Rationale

Profiles can share a profile-base. (ANC-118)

### Success Criteria

**Acceptance Criteria:**

- [ ] Check that each profile upgrade writes the profile-base to `.atm-bd/<base>/`. (ANC-117)
- [ ] Check that a requested profile upgrade either upgrades all profiles sharing its profile-base or is refused. (ANC-118)
### Related Documents

**Requirements:**

- REQ-HXB-0009 covers installation of the profile-base. (ANC-117)
