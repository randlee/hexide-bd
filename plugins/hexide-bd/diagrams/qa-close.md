# task.close (qa): flow

Rendered by sc-compose from `qa-close.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.close (qa)"]
  start --> hexide
  hexide["phase is running hexide-bd?"]
  request["stdin deserializes to a typed close request?"]
  bead["read the bead"]
  phase["bead belongs to this phase?"]
  route["this phase's QA bead?"]
  outcome["task_op.outcome?"]
  closed["bead closed? (only the assignee is rejected)"]
  findings["profile verify_qa_findings passes?"]
  inbox["caller's inbox clear?"]
  claim["caller still holds the claim (in_progress or hooked, assignee = caller)?"]
  accept["handled<br/>task.close + cron.trigger"]
  accept_give_back["handled<br/>task.close + cron.trigger"]
  not_applicable["not-applicable"]
  refused_claimed["refused: BEAD_STILL_CLAIMED"]
  refused_findings["refused: FINDINGS_NOT_POURED"]
  refused_inbox["refused: INBOX_NOT_CLEAR"]
  refused_not_closed["refused: BEAD_NOT_CLOSED"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  hexide -->|"other profile"| not_applicable
  hexide -->|"no phase file"| not_applicable
  hexide -->|"yes"| request
  request -->|"untyped or not a bead (Rand 16 Dec: untyped is not-applicable)"| not_applicable
  request -->|"yes"| bead
  bead -->|"not a bead in this repo's DB"| not_applicable
  bead -->|"read fails"| refused_read
  bead -->|"bead"| phase
  phase -->|"not this phase's bead"| not_applicable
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
  closed -->|"closed, or caller is not assignee"| inbox
  findings -->|"a listed id is not a stage:finding bead"| refused_findings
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
  style refused_claimed fill:#fde2e1,stroke:#b42318
  style refused_findings fill:#fde2e1,stroke:#b42318
  style refused_inbox fill:#fde2e1,stroke:#b42318
  style refused_not_closed fill:#fde2e1,stroke:#b42318
  style refused_read fill:#fde2e1,stroke:#b42318
```