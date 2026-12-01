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

Definitions: The hexide-lite task-close hook is the task-close hook of the hexide-lite profile. The closing agent is the ATM agent that requests the task close. An unread ATM message is a message in the closing agent's ATM inbox that the agent has not read; `atm list --pending-ack` counts these in its `unread` bucket. A pending acknowledgement is a message in the closing agent's ATM inbox that asks for an acknowledgement the agent has not yet sent; `atm list --pending-ack` counts these in its `pending_ack` bucket.

**MUST statements:**

- The hexide-lite task-close hook MUST answer refused for a task close while the closing agent has at least one unread ATM message or at least one pending acknowledgement.

### Rationale

Rand proposed this rule on 30 Nov 2026 at 09:44 PT and approved it at 18:13 PT (anchor ANC-005).

### Success Criteria

**Acceptance Criteria:**

- [ ] With one unread ATM message and no pending acknowledgement for the closing agent, the hexide-lite task-close hook answers refused.
- [ ] With one pending acknowledgement and no unread ATM message for the closing agent, the hexide-lite task-close hook answers refused.
- [ ] With `unread` and `pending_ack` both 0 in `atm list --pending-ack` for the closing agent, the hexide-lite task-close hook does not answer refused on account of this rule.

### Related Documents

docs/notes/2026-11-30-owner-statements.md