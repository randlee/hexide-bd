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

- For a completed task close whose bead is not closed and whose caller is the bead's assignee by the name rule in `plugins/hexide-bd/diagrams/hook-strategy.md` rule 2, the hexide-lite task-close hook MUST refuse it with the error identifier `BEAD_NOT_CLOSED`, unless the task-close request's `certify` value, after removing surrounding whitespace, equals `I certify bead <task-id> is closed` with `<task-id>` replaced by the current task's ID.

### Rationale

The owner's 09:32 statement says the ATM task close hook would verify the bead is closed or reject the close (anchor ANC-004). The owner later limited that check to the caller's own bead (ADR-HXB-0004; `plugins/hexide-bd/diagrams/dev-fix-close.yaml`, rule 4).

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on a completed task close without that certification whose bead has status open and whose caller is its assignee, and observes a refusal with the error identifier `BEAD_NOT_CLOSED`.
- [ ] With the other close checks passing, a test runs the hook on a completed task close whose bead has status open and whose caller is not its assignee, and observes an answer other than refused.
- [ ] With the other close checks passing, a test runs the hook on a completed task close whose bead has status closed and observes an answer other than refused.
- [ ] A test closes a task whose bead is open with `certify` equal to `I certify bead <task-id> is closed` for that task, and observes no refusal with the error identifier `BEAD_NOT_CLOSED`.

### Related Documents

- atm-bd REQ-ABT-0019: defines the error identifier `BEAD_NOT_CLOSED`.
- ADR-HXB-0004 and `plugins/hexide-bd/diagrams/dev-fix-close.yaml`, rule 4: define the assignee condition.
