# Requirement: Separately installable profiles

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0008: Separately installable profiles

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- hexide-bd MUST allow a repository to install hexide-bd-lite alone.
- hexide-bd MUST allow a repository to install hexide-bd-swarm alone.
- hexide-bd MUST allow a repository to install hexide-bd-lite and hexide-bd-swarm together.

### Rationale

ANC-142 specifies separately installable hexide-bd-lite and hexide-bd-swarm profiles; ANC-119 permits one or several profiles in a repository.

### Success Criteria

**Acceptance Criteria:**

- [ ] In separate scratch repositories, install hexide-bd-lite alone, hexide-bd-swarm alone, and both together; each installation succeeds.