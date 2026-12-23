# task.assign, hexide-bd hook: flow

Rendered by sc-compose from `task-assign.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.assign, hexide-bd hook"]
  start --> ready
  ready["bead open and all blockers closed?"]
  assignee["bead assignee is the assign target?"]
  accept["pass-through"]
  refused_owner["refused: TASK_NOT_ASSIGNEE"]
  refused_ready["refused: BEAD_NOT_READY"]
  ready -->|"read fails"| accept
  ready -->|"bead not open"| refused_ready
  ready -->|"a blocker not closed"| refused_ready
  ready -->|"open with all blockers closed"| assignee
  assignee -->|"different"| refused_owner
  assignee -->|"unassigned"| refused_owner
  assignee -->|"yes"| accept
  style accept fill:#dcfae6,stroke:#067647
  style refused_owner fill:#fde2e1,stroke:#b42318
  style refused_ready fill:#fde2e1,stroke:#b42318
```