# task.start, hexide-bd hook: flow

Rendered by sc-compose from `task-start.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["task.start, hexide-bd hook"]
  start --> request
  request["typed task start request?"]
  bead["bead exists and can be read?"]
  phase["bead belongs to this phase?"]
  route["belongs to this phase and has a stage?"]
  assignee["bead assignee equals the authenticated caller?"]
  accept["pass-through"]
  not_applicable["not-applicable"]
  warn_owner["handled: TASK_NOT_ASSIGNEE<br/>send + task.start"]
  warn_read["handled: CACHE_UNAVAILABLE<br/>send + task.start"]
  warn_request["pass-through: REQUEST_INVALID"]
  request -->|"no"| warn_request
  request -->|"yes"| bead
  bead -->|"not found"| not_applicable
  bead -->|"read fails"| warn_read
  bead -->|"yes"| phase
  phase -->|"other phase"| not_applicable
  phase -->|"this phase"| route
  route -->|"no phase file"| not_applicable
  route -->|"no stage"| not_applicable
  route -->|"yes"| assignee
  assignee -->|"different"| warn_owner
  assignee -->|"unassigned"| warn_owner
  assignee -->|"yes"| accept
  style accept fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style warn_owner fill:#dcfae6,stroke:#067647
  style warn_read fill:#dcfae6,stroke:#067647
  style warn_request fill:#dcfae6,stroke:#067647
```