# Requirement: Profile definition settings

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0016: Profile definition settings

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- Profile definition settings MUST default to the settings supplied by the package.
- Repository overrides of profile definition settings MUST be read only from `.atm-bd/<profile>/<profile>.toml`.

### Rationale

ANC-131 specifies package defaults and repository overrides for profile definition settings.

### Success Criteria

**Acceptance Criteria:**

- [ ] With no repository override, verify that profile definition settings use the package defaults.
- [ ] Provide a repository override at `.atm-bd/<profile>/<profile>.toml` and verify that it overrides the package settings; verify that other repository paths do not supply overrides.

### Related Documents

Source: ANC-131, `/Users/randlee/.config/atm/share/atm-bd/file-reorg-plan.md`, A4 Settings.