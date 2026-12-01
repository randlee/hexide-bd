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

Definitions: hexide-lite is the profile of hexide-bd whose phase file registers this task-close hook. The closing agent is the agent assigned the task being closed. Accepting a close means the hook answers handled for a task close. The next bead of an agent is a ready bead in the same phase that is assigned to that agent.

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