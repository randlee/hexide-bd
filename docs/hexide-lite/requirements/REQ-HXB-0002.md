# Requirement: hexide-lite close hook refuses a close while the bead is open

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-11-30  
**Owner:** Rand Lee  

---

## REQ-HXB-0002: hexide-lite close hook refuses a close while the bead is open

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- For a task close whose bead is not closed, the hexide-lite task-close hook MUST refuse it with the error identifier `BEAD_NOT_CLOSED`.

### Rationale

The owner's 09:32 statement says the ATM task close hook would verify the bead is closed or reject the close (anchor ANC-004).

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on a task close whose bead has status open and observes a refusal with the error identifier `BEAD_NOT_CLOSED`.
- [ ] A test runs the hexide-lite task-close hook on a task close whose bead has status closed and observes an answer other than refused.

### Related Documents

- atm-bd REQ-ABT-0019: defines the error identifier `BEAD_NOT_CLOSED`.
