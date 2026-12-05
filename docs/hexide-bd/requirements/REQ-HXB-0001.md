# Requirement: Profile dispatch: assignee from pour, no concurrent same-file tasks

**Status:** Draft  
**Version:** 0.2.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-12-03  
**Owner:** Rand Lee  

---

## REQ-HXB-0001: Profile dispatch: assignee from pour, no concurrent same-file tasks

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- A profile MUST assign a bead only to the assignee recorded on that bead.

**MUST NOT statements:**

- In hexide-lite, the lead MUST NOT assign a bead that changes a file which an open ATM task also changes.

### Rationale

Owner anchor ANC-006 ("asignee should be assigned at pour."), approved by Rand on 30 Nov 2026 at 18:13 PT. Rand on 3 Dec 2026 at 18:35 PT removed the busy-crate check, superseding ANC-007 ("max 1-per-crate") for the cron: the atm task queue runs one task at a time, and in hexide-lite the lead must not assign work on the same files at the same time.

### Success Criteria

**Acceptance Criteria:**

- [ ] For a ready bead whose `assignee` is agent N, every `atm task assign` the hook or the cron issues for it names N.
- [ ] With an open ATM task changing file F, the hexide-lite lead issues no `atm task assign` for a bead that changes F.
