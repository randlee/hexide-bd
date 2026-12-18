# task.close (refused/cancelled): flow

Rendered by sc-compose from `task-refused.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.close (refused/cancelled)"]
  start --> claim
  claim["caller still holds the claim (in_progress or hooked, assignee = caller)?"]
  accept_give_back["handled<br/>task.close + cron.trigger"]
  refused_claimed["refused: BEAD_STILL_CLAIMED"]
  claim -->|"yes, in_progress"| refused_claimed
  claim -->|"yes, hooked"| refused_claimed
  claim -->|"no: someone else holds it"| accept_give_back
  claim -->|"no"| accept_give_back
  style accept_give_back fill:#dcfae6,stroke:#067647
  style refused_claimed fill:#fde2e1,stroke:#b42318
```