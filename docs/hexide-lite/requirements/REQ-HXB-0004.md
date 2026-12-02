# Requirement: hexide-lite close hook assigns the closer's next ready bead

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-11-30  
**Owner:** Rand Lee  

---

## REQ-HXB-0004: hexide-lite close hook assigns the closer's next ready bead

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- After accepting a close, the hexide-lite task-close hook MUST return an `atm task assign` command for the closing agent's next bead when one exists.

### Rationale

The owner's 09:32 statement (anchor ANC-014): "check bd ready for another task 'atm task assign <agent> bead-id'".

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on an accepted close while `bd ready` reports a ready bead of the phase whose assignee is the closing agent, and observes an `atm task assign` command for the closing agent's next bead in the hook's answer.

### Dependencies

**Requires:**

- REQ-HXB-0001