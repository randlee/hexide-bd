# task.close (dev/fix): flow

Rendered by sc-compose from `dev-fix-close.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.close (dev/fix)"]
  start --> verify
  verify["profile verify_dev_evidence passes?"]
  certify["Certified close skips bead state?"]
  closed["bead closed? (only the assignee is rejected; Rand 5 Dec)"]
  inbox["caller's inbox clear?"]
  accept["handled<br/>task.close + cron.trigger"]
  refused_inbox["refused: INBOX_NOT_CLEAR"]
  refused_not_closed["refused: BEAD_NOT_CLOSED"]
  refused_plugin["refused: FIX_EVIDENCE"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  verify -->|"refusal"| refused_plugin
  verify -->|"git cannot be read"| refused_read
  verify -->|"none"| certify
  verify -->|"certified git cannot be read"| refused_read
  certify -->|"valid"| inbox
  certify -->|"absent"| closed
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
  style accept fill:#dcfae6,stroke:#067647
  style refused_inbox fill:#fde2e1,stroke:#b42318
  style refused_not_closed fill:#fde2e1,stroke:#b42318
  style refused_plugin fill:#fde2e1,stroke:#b42318
  style refused_read fill:#fde2e1,stroke:#b42318
```