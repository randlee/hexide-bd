# Requirement: hexide-lite close hook refuses a close while the closer's inbox is not clear

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-11-30  
**Owner:** Rand Lee  

---

## REQ-HXB-0003: hexide-lite close hook refuses a close while the closer's inbox is not clear

**Status:** Draft  

### Requirement Statement

**MUST statements:**

- The hexide-lite task-close hook MUST refuse a task close with the error identifier `INBOX_NOT_CLEAR` while the closing agent has at least one unread message or at least one pending ack.

### Rationale

Rand proposed this rule on 30 Nov 2026 at 09:44 PT and approved it at 18:13 PT (anchor ANC-005). On 1 Dec 2026 arch-ai ruled that this record holds the refusal policy for an unclear inbox; atm-bd REQ-ABT-0020 defines the error identifier `INBOX_NOT_CLEAR` and its Fix. The inbox read is the one `atm list` call in `plugins/hexide-bd/diagrams/dev-fix-close.yaml` and `qa-close.yaml`; it counts unread messages in its `unread` bucket and pending acks in its `pending_ack` bucket.

### Success Criteria

**Acceptance Criteria:**

- [ ] With one unread message and no pending ack for the closing agent, the hexide-lite task-close hook refuses the task close with the error identifier `INBOX_NOT_CLEAR`.
- [ ] With one pending ack and no unread message for the closing agent, the hexide-lite task-close hook refuses the task close with the error identifier `INBOX_NOT_CLEAR`.
- [ ] With `unread` and `pending_ack` both 0 for the closing agent, the hexide-lite task-close hook does not refuse the task close with the error identifier `INBOX_NOT_CLEAR`.

### Related Documents

docs/notes/2026-11-30-owner-statements.md

atm-bd REQ-ABT-0020 (error identifier `INBOX_NOT_CLEAR`; cited by id, not in Requires).