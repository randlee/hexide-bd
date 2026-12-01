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

Definitions: hexide-lite is the profile of hexide-bd whose phase file registers this task-close hook. The closing agent is the agent assigned the task being closed. A ready bead is a bead that `bd ready` lists. The closing agent's next ready bead is the first ready bead in the `bd ready` output that meets three conditions: it is a child, or a child of a child, of the root bead named by the phase file of the closed task, as `bd` parent-child dependencies record; its bd `assignee` field names the closing agent; and REQ-HXB-0001 permits assigning it. A closing agent with no such bead has no next ready bead.

**MUST statements:**

- When the hexide-lite task-close hook answers handled for a task close and the closing agent has a next ready bead, its commands MUST include the command `atm task assign <agent> <bead-id>` with the closing agent as `<agent>` and that next ready bead as `<bead-id>`.

### Rationale

The owner's 09:32 statement says the ATM task close hook would check bd ready for another task and assign it with `atm task assign <agent> bead-id` (anchor ANC-014), so an agent that finishes a bead is given its next one without waiting. Which beads an agent may be assigned is set by REQ-HXB-0001.

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on a task close whose bead is closed while `bd ready` lists a bead of the same phase that REQ-HXB-0001 lets the closing agent take, and observes the answer handled with exactly one `atm task assign` command naming the closing agent and that bead.
- [ ] A test runs the hexide-lite task-close hook on a task close while `bd ready` lists no such bead, and observes no `atm task assign` command in its answer.

### Dependencies

**Requires:**

- REQ-HXB-0001