# task.start, hexide-bd hook: flow

Rendered by sc-compose from `task-start.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["task.start, hexide-bd hook"]) --> request
  request{"typed task start request?"}
  bead{"bead exists and can be read?"}
  route{"belongs to this phase and has a stage?"}
  assignee{"bead assignee equals the authenticated caller?"}
  accept["pass-through"]:::ok
  not-applicable["not-applicable"]:::na
  refused-owner["refused: TASK_NOT_ASSIGNEE"]:::refused
  refused-read["refused: CACHE_UNAVAILABLE"]:::refused
  refused-request["refused: REQUEST_INVALID"]:::refused
  request -->|"no"| refused-request
  request -->|"yes"| bead
  bead -->|"not found"| not-applicable
  bead -->|"read fails"| refused-read
  bead -->|"yes"| route
  route -->|"other phase"| not-applicable
  route -->|"no phase file"| not-applicable
  route -->|"no stage"| not-applicable
  route -->|"yes"| assignee
  assignee -->|"different"| refused-owner
  assignee -->|"unassigned"| refused-owner
  assignee -->|"yes"| accept
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```