# Decision: QA task.close decision diagram

**Status:** Approved  
**Version:** 0.1.0  
**Created:** 2026-12-07  
**Last Updated:** 2026-12-17  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-07  

---

## ADR-HXB-0006: QA task.close decision diagram

**Status:** Approved  

### Context
Hook rules: [hook-strategy.md](../../../plugins/hexide-bd/diagrams/hook-strategy.md).

How can ADR-HXB-0006 show the QA task.close decision at the required revision? The diagram must reflect `plugins/hexide-bd/diagrams/qa-close.yaml`, and CI must compare the embedded Mermaid byte for byte with the Mermaid that `scripts/render_diagrams.py` produces from that YAML.

Use `plugins/hexide-bd/diagrams/qa-close.yaml` as the single source for the QA task.close diagram. From that source, `scripts/render_diagrams.py` regenerates the following embedded Mermaid in the Decision of ADR-HXB-0006. The embedded diagram and the renderer’s Mermaid output must match byte for byte.

### Decision

```mermaid
flowchart TD
  start["task.close (qa)"]
  start --> hexide
  hexide["phase is running hexide-bd?"]
  request["stdin deserializes to a typed close request?"]
  certify["Non-empty certify (I certify bead {task_id} is closed)? (after ATM_HOOK_TIMEOUT; a findings var picks the QA shape check, else the dev evidence check; Rand 16 Dec)"]
  bead["read the bead"]
  phase["bead belongs to this phase?"]
  route["this phase's QA bead?"]
  outcome["task_op.outcome? (none: untyped, not-applicable)"]
  closed["bead closed? (only the assignee is rejected)"]
  findings["profile verify_qa_findings passes?"]
  inbox["caller's inbox clear?"]
  claim["caller still holds the claim (in_progress or hooked, assignee = caller)?"]
  accept["handled<br/>task.close + cron.trigger"]
  accept_give_back["handled<br/>task.close + cron.trigger"]
  not_applicable["not-applicable"]
  refused_certify["refused: REQUEST_INVALID"]
  refused_claimed["refused: BEAD_STILL_CLAIMED"]
  refused_findings["refused: FINDINGS_NOT_POURED"]
  refused_findings_invalid["refused: REQUEST_INVALID"]
  refused_inbox["refused: INBOX_NOT_CLEAR"]
  refused_not_closed["refused: BEAD_NOT_CLOSED"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  refused_request["refused: REQUEST_INVALID"]
  hexide -->|"other profile"| not_applicable
  hexide -->|"no or unreadable phase file (Rand 16 Dec)"| not_applicable
  hexide -->|"yes"| request
  request -->|"untyped: no request.task_op"| not_applicable
  request -->|"invalid model in a hexide phase (Rand 17 Dec 00:32)"| refused_request
  request -->|"yes"| certify
  certify -->|"malformed"| refused_certify
  certify -->|"valid: no bd calls; findings checked for shape only (Rand 16 Dec)"| inbox
  certify -->|"absent"| bead
  bead -->|"not a bead in this repo's DB"| not_applicable
  bead -->|"read fails"| refused_read
  bead -->|"bead"| phase
  phase -->|"not this phase's bead, or a stage in no close diagram (Rand 16 Dec)"| not_applicable
  phase -->|"this phase"| route
  route -->|"stage:dev or stage:fix"| not_applicable
  route -->|"stage:qa"| outcome
  route -->|"stage:findings-audit"| outcome
  outcome -->|"completed"| findings
  outcome -->|"refused"| claim
  outcome -->|"cancelled"| claim
  closed -->|"open, caller is assignee"| refused_not_closed
  closed -->|"in_progress, caller is assignee"| refused_not_closed
  closed -->|"hooked, caller is assignee"| refused_not_closed
  closed -->|"blocked, caller is assignee"| refused_not_closed
  closed -->|"deferred, caller is assignee"| refused_not_closed
  closed -->|"pinned, caller is assignee"| refused_not_closed
  closed -->|"closed, or caller is not assignee"| inbox
  findings -->|"a listed id is not a stage:finding bead"| refused_findings
  findings -->|"a listed finding's parent is not the phase root"| refused_findings
  findings -->|"findings is not a list of {id}"| refused_findings_invalid
  findings -->|"every listed id is a stage:finding bead"| closed
  findings -->|"no findings"| closed
  findings -->|"findings audit: a listed finding is closed"| refused_findings
  findings -->|"findings audit: every listed finding is open"| closed
  inbox -->|"read fails"| refused_read
  inbox -->|"unread"| refused_inbox
  inbox -->|"pending ack"| refused_inbox
  inbox -->|"clear"| accept
  claim -->|"yes, in_progress"| refused_claimed
  claim -->|"yes, hooked"| refused_claimed
  claim -->|"no"| accept_give_back
  style accept fill:#dcfae6,stroke:#067647
  style accept_give_back fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style refused_certify fill:#fde2e1,stroke:#b42318
  style refused_claimed fill:#fde2e1,stroke:#b42318
  style refused_findings fill:#fde2e1,stroke:#b42318
  style refused_findings_invalid fill:#fde2e1,stroke:#b42318
  style refused_inbox fill:#fde2e1,stroke:#b42318
  style refused_not_closed fill:#fde2e1,stroke:#b42318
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
