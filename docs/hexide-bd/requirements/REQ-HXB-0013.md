# Requirement: Repository-level provider and profile settings

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0013: Repository-level provider and profile settings

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- The system MUST read the repository’s `[provider]` settings from `.atm-bd/shared.toml`.
- The system MUST work with a phase file that does not contain `[provider]` settings.

**MUST NOT statements:**

- Phase files MUST NOT contain `[provider]` settings.

### Rationale

ANC-085 places provider settings once per repository rather than in each phase.

### Success Criteria

**Acceptance Criteria:**

- [ ] Verify that `[provider]` settings are read from `.atm-bd/shared.toml`.
- [ ] Verify that a phase file without `[provider]` settings works.