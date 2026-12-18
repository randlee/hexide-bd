# Decision: Dev/fix task.close decision diagram

**Status:** Approved  
**Version:** 0.1.0  
**Created:** 2026-12-05  
**Last Updated:** 2026-12-17  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-05  

---

## ADR-HXB-0004: Dev/fix task.close decision diagram

**Status:** Approved  

### Context
Hook rules: [hook-strategy.md](../../../plugins/hexide-bd/diagrams/hook-strategy.md).

How can ADR-HXB-0004 show the dev/fix task.close decision at the required revision? The diagram must reflect `plugins/hexide-bd/diagrams/dev-fix-close.yaml`, and CI must compare the embedded Mermaid byte for byte with the Mermaid that `scripts/render_diagrams.py` produces from that YAML.

A completed dev/fix task close carries exactly one evidence form: `fixed`, `not_reproducible`, or `declined` (the architect’s ruling on a reproduced and measured fix).

Use `plugins/hexide-bd/diagrams/dev-fix-close.yaml` as the single source for the dev/fix task.close diagram. From that source, `scripts/render_diagrams.py` regenerates the following embedded Mermaid in the Decision of ADR-HXB-0004. The embedded diagram and the renderer’s Mermaid output must match byte for byte.

### Decision

```mermaid
flowchart TD
  start["task.close (dev/fix)"]
  start --> hexide
  hexide["phase is running hexide-bd?"]
  request["stdin deserializes to a typed close request?"]
  certify["Non-empty certify (I certify bead {task_id} is closed)? (after ATM_HOOK_TIMEOUT; a findings var picks the QA shape check, else the dev evidence check; Rand 16 Dec)"]
  certified_verify["profile verify_dev_evidence passes? (git only; the vars carry the close JSON, Rand 16 Dec)"]
  bead["read the bead"]
  phase["bead belongs to this phase?"]
  route["this phase's dev/fix bead?"]
  outcome["task_op.outcome? (none: untyped, not-applicable)"]
  verify["profile verify_dev_evidence passes?"]
  closed["bead closed? (only the assignee is rejected; Rand 5 Dec)"]
  inbox["caller's inbox clear?"]
  claim["caller still holds the claim (in_progress or hooked, assignee = caller)?"]
  accept["handled<br/>task.close + cron.trigger"]
  accept_give_back["handled<br/>task.close + cron.trigger"]
  not_applicable["not-applicable"]
  qa_delegated["handled<br/>task.close + cron.trigger"]
  refused_certify["refused: REQUEST_INVALID"]
  refused_claimed["refused: BEAD_STILL_CLAIMED"]
  refused_inbox["refused: INBOX_NOT_CLEAR"]
  refused_not_closed["refused: BEAD_NOT_CLOSED"]
  refused_plugin["refused: FIX_EVIDENCE"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  refused_request["refused: REQUEST_INVALID"]
  hexide -->|"other profile"| not_applicable
  hexide -->|"no or unreadable phase file (Rand 16 Dec)"| not_applicable
  hexide -->|"yes"| request
  request -->|"untyped: no request.task_op"| not_applicable
  request -->|"invalid model in a hexide phase (Rand 17 Dec 00:32)"| refused_request
  request -->|"yes"| certify
  certify -->|"malformed"| refused_certify
  certify -->|"non-empty certify lacks required acknowledgement words (Rand 17 Dec 21:24)"| refused_certify
  certify -->|"certify names the wrong task (Rand 17 Dec 21:24)"| refused_certify
  certify -->|"valid: no bd calls"| certified_verify
  certify -->|"absent"| bead
  certified_verify -->|"refusal"| refused_plugin
  certified_verify -->|"git cannot be read"| refused_read
  certified_verify -->|"none"| inbox
  bead -->|"not a bead in this repo's DB"| not_applicable
  bead -->|"read fails"| refused_read
  bead -->|"bead"| phase
  phase -->|"no stage: label, or no phase file"| not_applicable
  phase -->|"this phase"| route
  route -->|"stage:plan, review, triage or land: report close, no checks (Rand 16 Dec)"| not_applicable
  route -->|"stage:qa or stage:findings-audit"| qa_delegated
  route -->|"stage:dev or stage:fix"| outcome
  outcome -->|"completed"| verify
  outcome -->|"refused"| claim
  outcome -->|"cancelled"| claim
  verify -->|"refusal"| refused_plugin
  verify -->|"git cannot be read"| refused_read
  verify -->|"none"| closed
  closed -->|"open, caller is assignee"| refused_not_closed
  closed -->|"in_progress, caller is assignee"| refused_not_closed
  closed -->|"hooked, caller is assignee"| refused_not_closed
  closed -->|"blocked, caller is assignee"| refused_not_closed
  closed -->|"deferred, caller is assignee"| refused_not_closed
  closed -->|"pinned, caller is assignee"| refused_not_closed
  closed -->|"not closed, caller is not assignee"| inbox
  closed -->|"closed"| inbox
  inbox -->|"read fails"| refused_read
  inbox -->|"unread"| refused_inbox
  inbox -->|"pending ack"| refused_inbox
  inbox -->|"clear"| accept
  claim -->|"yes, in_progress"| refused_claimed
  claim -->|"yes, hooked"| refused_claimed
  claim -->|"no: someone else holds it"| accept_give_back
  claim -->|"no"| accept_give_back
  style accept fill:#dcfae6,stroke:#067647
  style accept_give_back fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style qa_delegated fill:#dcfae6,stroke:#067647
  style refused_certify fill:#fde2e1,stroke:#b42318
  style refused_claimed fill:#fde2e1,stroke:#b42318
  style refused_inbox fill:#fde2e1,stroke:#b42318
  style refused_not_closed fill:#fde2e1,stroke:#b42318
  style refused_plugin fill:#fde2e1,stroke:#b42318
  style refused_read fill:#fde2e1,stroke:#b42318
  style refused_request fill:#fde2e1,stroke:#b42318
```

### Rationale
Rendering the diagram from the YAML avoids keeping a second copy up to date by hand.

### Consequences
**Positive:**
- CI detects any difference between the generated and embedded Mermaid.

**Negative:**
- CI must obtain the renderer’s Mermaid output to perform the comparison.

### Alternatives Considered
#### Alternative 1: Compare the diagrams visually
**Description:**
Check whether the embedded and generated diagrams look the same.
**Why Rejected:**
Two diagrams can look the same while their Mermaid differs by a byte.
