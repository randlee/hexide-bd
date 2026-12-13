# Requirement: Role instruction content

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-12  
**Last Updated:** 2026-12-12  
**Owner:** Rand Lee  

---

## REQ-HXB-0015: Role instruction content

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- Every role line returned by `atm-bd instructions` MUST name its profile.
- When `.atm/roles/<role>.md` exists for the agent role, `atm-bd instructions` MUST include its text.
- The role text returned by `atm-bd instructions` MUST be the same for every harness.

### Rationale

ANC-021, ANC-061 and ANC-063 govern the presentation and content of role instructions.

### Success Criteria

**Acceptance Criteria:**

- [ ] Check that each returned role line names its profile (ANC-021).
- [ ] Provide a role file for the agent role and check that its text is included (ANC-061).
- [ ] Compare the returned role text across harnesses (ANC-063).