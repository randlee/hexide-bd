# Requirement: Profile dispatch: one agent per crate, assignee from pour

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-11-30  
**Owner:** Rand Lee  

---

## REQ-HXB-0001: Profile dispatch: one agent per crate, assignee from pour

**Status:** Draft  

### Requirement Statement

Definitions: The profiles this record governs are the two hexide-bd orchestration profiles, hexide-lite and hexide-swarm. A crate is one Rust crate of the repository being built. The crate of a work bead is the crate of its parent feature bead. A bead is in progress when its bd status is `in_progress`. The assignee of a bead is the agent name in the bead's bd `assignee` field. To pour a bead is to create it in bd from the plan; the hexide-planning skill sets the assignee at that moment. To assign a bead is to run `atm task assign <agent> <bead-id>`, which hands the bead to that agent; the task-close hook and the cron of each profile (hexide-lite and hexide-swarm) are the callers that assign beads.

**MUST statements:**

- A profile MUST assign a bead only to the assignee recorded on that bead.

**MUST NOT statements:**

- A profile MUST NOT assign a bead in a crate while another bead in that crate is in progress.

### Rationale

Owner anchors ANC-007 ("max 1-per-crate") and ANC-006 ("asignee should be assigned at pour."), approved by Rand on 30 Nov 2026 at 18:13 PT.

### Success Criteria

**Acceptance Criteria:**

- [ ] With bead A `in_progress` in crate X and bead B ready in crate X, running the task-close hook or the cron issues no `atm task assign` for B.
- [ ] For a ready bead whose `assignee` is agent N, every `atm task assign` the hook or the cron issues for it names N.