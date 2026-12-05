# task.start / task.assign ownership: flow

Rendered by sc-compose from `task-start.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.start / task.assign ownership"]
  start --> request
  request["typed ownership request?"]
  bead["bead can be read?"]
  assignee["bead assignee equals caller?"]
  accept["pass-through"]
  not_applicable["not-applicable"]
  warn_owner["pass-through: TASK_NOT_ASSIGNEE"]
  request -->|"no"| accept
  request -->|"yes"| bead
  bead -->|"not found"| not_applicable
  bead -->|"read fails"| accept
  bead -->|"yes"| assignee
  assignee -->|"different"| warn_owner
  assignee -->|"unassigned"| warn_owner
  assignee -->|"yes"| accept
  style accept fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style warn_owner fill:#dcfae6,stroke:#067647
```