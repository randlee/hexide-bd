# phase cron tick (every 30 s), hexide-bd cron: flow

Rendered by sc-compose from `phase-cron.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["phase cron tick (every 30 s), hexide-bd cron"]) --> identity
  identity{"authenticated caller identity present?"}
  phase{"phase root open?"}
  close-pass{"bottom-up close of parents whose children are all closed and with no open blockers (never leaves)"}
  stage{"ready bead stage?"}
  ci{"CI passing on the current top-of-stack head?"}
  duplicate{"bead already has an open ATM task?"}
  gate{"wave gate passes?"}
  metadata{"dispatch metadata complete?"}
  assignee{"pour-named assignee available (lead for LAND)?"}
  load{"recipient has room (pour-named assignee; lead for LAND)?"}
  assign["assign<br/>atm task assign #lt;assignee#gt; --task-id #lt;bead#gt;"]:::ok
  error["pass-through: cron-output error"]:::ok
  hold["hold: report to lead"]:::ok
  refused-identity["refused: caller.identity is required"]:::refused
  skip["skip"]:::ok
  stop["pass-through: no dispatch; the cron.stop hook reports stop"]:::ok
  identity -->|"no"| refused-identity
  identity -->|"yes"| phase
  phase -->|"root missing, or cache/ATM read fails"| error
  phase -->|"closed"| stop
  phase -->|"open"| close-pass
  close-pass -->|"done"| duplicate
  stage -->|"subtask"| skip
  stage -->|"any other stage"| skip
  stage -->|"land"| ci
  stage -->|"qa or review"| gate
  stage -->|"dev or fix"| gate
  ci -->|"pending, failed, unavailable or other head"| hold
  ci -->|"passing"| gate
  duplicate -->|"yes"| skip
  duplicate -->|"no"| stage
  gate -->|"hold"| hold
  gate -->|"pass"| metadata
  metadata -->|"missing"| hold
  metadata -->|"complete"| assignee
  assignee -->|"no"| hold
  assignee -->|"yes"| load
  load -->|"2 or more open tasks"| skip
  load -->|"quality-mgr"| assign
  load -->|"fewer than 2"| assign
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```