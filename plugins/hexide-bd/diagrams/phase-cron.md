# phase cron tick (every 30 s), hexide-bd cron: flow

Rendered by sc-compose from `phase-cron.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["phase cron tick (every 30 s), hexide-bd cron"]) --> identity
  identity{"authenticated caller identity present?"}
  hook{"cron hook?"}
  journal{"drain journal, collect escalations, then sync phase cache"}
  stop-check{"sync and read phase root; any pending writes?"}
  prepare{"prepare selected assignment: check readiness and record phase; review uses existing path pending upstream Review stage"}
  retry{"unconfirmed assignments?"}
  emit{"pack cron output within ATM limits; report escalations then mark announced"}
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
  emitted["pass-through: packed cron-output and any assignments"]:::ok
  error["pass-through: cron-output error"]:::ok
  hold["hold: report to lead"]:::ok
  refused-identity["refused: caller.identity is required"]:::refused
  skip["skip"]:::ok
  stop-false["stop: false"]:::ok
  stop-true["stop: true"]:::ok
  identity -->|"no"| refused-identity
  identity -->|"yes"| hook
  hook -->|"cron.tick"| journal
  hook -->|"cron.stop"| stop-check
  journal -->|"drain or sync fails"| error
  journal -->|"drained and synced"| phase
  stop-check -->|"pending #gt; 0"| stop-false
  stop-check -->|"no pending and root closed"| stop-true
  stop-check -->|"no pending and root open, or read fails"| stop-false
  prepare -->|"prepared or review"| retry
  prepare -->|"preparation refuses; report and omit assignment"| retry
  retry -->|"fresh assignments proceed"| emit
  retry -->|"attempt not confirmed; report and hold for this tick"| emit
  retry -->|"retry one held assignment in bead-id rotation"| emit
  emit -->|"packed successfully; acknowledge escalations"| emitted
  emit -->|"packing exceeds limits; leave escalations unannounced"| error
  phase -->|"root missing, or cache/ATM read fails"| error
  phase -->|"closed"| emit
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
  assign -->|"after the pass"| prepare
  hold -->|"after the pass"| prepare
  skip -->|"after the pass"| prepare
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```