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

Definitions: The hexide-lite task-close hook is the task-close hook of the hexide-lite profile, one of the two hexide-bd orchestration profiles. The bead of a task close is the bead of the task being closed. A bead is closed when its bd status is `closed`; a bead with any other bd status is not closed. The what-to-fix of the refused answer is the one the refusal fix lookup of REQ-ABT-0006 gives.

**MUST statements:**

- For a task close whose bead is not closed, the hexide-lite task-close hook MUST answer refused.

### Rationale

The owner's 09:32 statement says the ATM task close hook would verify the bead is closed or reject the close (anchor ANC-004).

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on a task close whose bead has status open and observes the answer refused.
- [ ] A test runs the hexide-lite task-close hook on a task close whose bead has status closed and observes an answer other than refused.
