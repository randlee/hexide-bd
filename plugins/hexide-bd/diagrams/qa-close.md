# task.close (qa): flow

Rendered by sc-compose from `qa-close.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.close (qa)"]
  start --> certify
  certify["Certified close skips finding records and bead state?"]
  findings["profile verify_qa_findings passes?"]
  closed["bead closed? (only the assignee is rejected)"]
  inbox["caller's inbox clear?"]
  accept["handled<br/>task.close + cron.trigger"]
  refused_findings["refused: FINDINGS_NOT_POURED"]
  refused_inbox["refused: INBOX_NOT_CLEAR"]
  refused_not_closed["refused: BEAD_NOT_CLOSED"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  certify -->|"valid; shape already validated"| inbox
  certify -->|"absent"| findings
  findings -->|"a listed id is not a stage:finding bead"| refused_findings
  findings -->|"a listed finding's parent is not the phase root"| refused_findings
  findings -->|"every listed id is a stage:finding bead"| closed
  findings -->|"no findings"| closed
  findings -->|"findings audit: a listed finding is closed"| refused_findings
  findings -->|"findings audit: every listed finding is open"| closed
  closed -->|"open, caller is assignee"| refused_not_closed
  closed -->|"in_progress, caller is assignee"| refused_not_closed
  closed -->|"hooked, caller is assignee"| refused_not_closed
  closed -->|"blocked, caller is assignee"| refused_not_closed
  closed -->|"deferred, caller is assignee"| refused_not_closed
  closed -->|"pinned, caller is assignee"| refused_not_closed
  closed -->|"closed, or caller is not assignee"| inbox
  inbox -->|"read fails"| refused_read
  inbox -->|"unread"| refused_inbox
  inbox -->|"pending ack"| refused_inbox
  inbox -->|"clear"| accept
  style accept fill:#dcfae6,stroke:#067647
  style refused_findings fill:#fde2e1,stroke:#b42318
  style refused_inbox fill:#fde2e1,stroke:#b42318
  style refused_not_closed fill:#fde2e1,stroke:#b42318
  style refused_read fill:#fde2e1,stroke:#b42318
```