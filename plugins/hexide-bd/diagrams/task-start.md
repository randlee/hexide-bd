# task.start, hexide-bd hook: flow

Rendered by sc-compose from `task-start.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.start, hexide-bd hook"]
  start --> assignee
  assignee["bead assignee is the authenticated caller?"]
  accept["pass-through"]
  refused_owner["refused: TASK_NOT_ASSIGNEE"]
  assignee -->|"read fails"| accept
  assignee -->|"different"| refused_owner
  assignee -->|"unassigned"| refused_owner
  assignee -->|"yes"| accept
  style accept fill:#dcfae6,stroke:#067647
  style refused_owner fill:#fde2e1,stroke:#b42318
```