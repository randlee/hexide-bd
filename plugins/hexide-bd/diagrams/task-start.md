# task.start, hexide-bd hook: flow

Rendered by sc-compose from `task-start.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.start, hexide-bd hook"]
  start --> request
  request["typed task start request?"]
  bead["bead exists and can be read?"]
  route["belongs to this phase and has a stage?"]
  assignee["bead assignee equals the authenticated caller?"]
  accept["pass-through"]
  not_applicable["not-applicable"]
  refused_owner["refused: TASK_NOT_ASSIGNEE"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  refused_request["refused: REQUEST_INVALID"]
  request -->|"no"| refused_request
  request -->|"yes"| bead
  bead -->|"not found"| not_applicable
  bead -->|"read fails"| refused_read
  bead -->|"yes"| route
  route -->|"other phase"| not_applicable
  route -->|"no phase file"| not_applicable
  route -->|"no stage"| not_applicable
  route -->|"yes"| assignee
  assignee -->|"different"| refused_owner
  assignee -->|"unassigned"| refused_owner
  assignee -->|"yes"| accept
  style accept fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style refused_owner fill:#fde2e1,stroke:#b42318
  style refused_read fill:#fde2e1,stroke:#b42318
  style refused_request fill:#fde2e1,stroke:#b42318
```