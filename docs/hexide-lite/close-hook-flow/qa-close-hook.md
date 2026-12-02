# hexide_task_close_hook: close-hook flow

Rendered by sc-compose from `qa-close-hook.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["hexide_task_close_hook"]) --> applies
  applies{"task.close, phase runs hexide-lite, task id given?"}
  mine{"a hexide-lite task bead under the phase root?"}
  owner{"bead assigned to the caller?"}
  status{"bead status"}
  kind{"qa-check bead?"}
  reason{"close reason"}
  commit{"commit checks in the worktree"}
  inbox{"caller's inbox clear?"}
  dispatch{"next ready bead for the caller; QA checks this close unblocked"}
  handled-both["handled<br/>task.close + task.assign next + task.assign check"]
  handled-check["handled<br/>task.close + task.assign check (qa-check, head = origin/#lt;branch#gt; now)"]
  handled-close-only["handled<br/>task.close"]
  handled-next["handled<br/>task.close + task.assign next (dev-assignment)"]
  not-applicable["not-applicable"]
  refused-brief["refused: BEAD.BRIEF"]
  refused-commit["refused: COMMIT.*"]
  refused-inbox["refused: INBOX.NOT_CLEAR"]
  refused-not-yours["refused: BEAD.NOT_YOURS"]
  refused-open["refused: BEAD.OPEN"]
  refused-read["refused: COMMAND.FAILED"]
  refused-reason["refused: BEAD.REASON"]
  applies -->|"other hook"| not-applicable
  applies -->|"no task id"| not-applicable
  applies -->|"phase not hexide-lite"| not-applicable
  applies -->|"phase file unreadable"| not-applicable
  applies -->|"yes"| mine
  mine -->|"bd show fails"| not-applicable
  mine -->|"not a task"| not-applicable
  mine -->|"no hexide-lite label"| not-applicable
  mine -->|"parent chain misses root"| not-applicable
  mine -->|"yes"| owner
  owner -->|"other agent"| refused-not-yours
  owner -->|"caller"| status
  status -->|"blocked with '## Not done'"| inbox
  status -->|"open"| refused-open
  status -->|"blocked, no notes"| refused-open
  status -->|"closed"| kind
  kind -->|"qa-check, 'verified at #lt;sha#gt;'"| inbox
  kind -->|"qa-check, 'failed: #lt;bead#gt;'"| inbox
  kind -->|"qa-check, other reason"| refused-reason
  kind -->|"fix bead"| reason
  reason -->|"'not_reproducible: ...'"| inbox
  reason -->|"other"| refused-reason
  reason -->|"'fixed at #lt;sha#gt;'"| commit
  commit -->|"no worktree or paths"| refused-brief
  commit -->|"sha not a commit"| refused-commit
  commit -->|"not on origin/#lt;branch#gt;"| refused-commit
  commit -->|"subject or trailer wrong"| refused-commit
  commit -->|"path outside metadata.paths"| refused-commit
  commit -->|"ok"| inbox
  inbox -->|"read fails"| refused-read
  inbox -->|"unread #gt; 0"| refused-inbox
  inbox -->|"pending ack #gt; 0"| refused-inbox
  inbox -->|"clear"| dispatch
  dispatch -->|"read fails"| refused-read
  dispatch -->|"no next, no checks"| handled-close-only
  dispatch -->|"next already queued, no checks"| handled-close-only
  dispatch -->|"next, no checks"| handled-next
  dispatch -->|"no next, a check"| handled-check
  dispatch -->|"check belongs to another fix"| handled-close-only
  dispatch -->|"next and a check"| handled-both
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
  class handled-both ok  class handled-check ok  class handled-close-only ok  class handled-next ok  class not-applicable na  class refused-brief refused  class refused-commit refused  class refused-inbox refused  class refused-not-yours refused  class refused-open refused  class refused-read refused  class refused-reason refused```