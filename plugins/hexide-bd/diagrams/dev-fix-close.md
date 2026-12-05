# task.close (dev/fix), hexide-bd hook: flow

Rendered by sc-compose from `dev-fix-close.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["task.close (dev/fix), hexide-bd hook"]) --> request
  request{"stdin deserializes to a typed close request?"}
  bead{"read the bead"}
  route{"this phase's dev/fix bead?"}
  outcome{"task_op.outcome?"}
  claim{"caller still holds the claim (in_progress or hooked, assignee = caller)?"}
  evidence{"report carries one typed fix evidence block (fixed sha or not_reproducible)?"}
  verify{"fixed sha exists in the repo (not_reproducible skips)?"}
  closed{"bead closed?"}
  inbox{"caller's inbox clear?"}
  accept["handled<br/>task.close + cron.trigger"]:::ok
  accept-give-back["pass-through"]:::ok
  not-applicable["not-applicable"]:::na
  warn-claimed["pass-through: BEAD_STILL_CLAIMED"]:::ok
  warn-evidence["pass-through: FIX_EVIDENCE"]:::ok
  warn-inbox["pass-through: INBOX_NOT_CLEAR"]:::ok
  warn-not-closed["pass-through: BEAD_NOT_CLOSED"]:::ok
  warn-read["pass-through: CACHE_UNAVAILABLE"]:::ok
  warn-request["pass-through: REQUEST_INVALID"]:::ok
  warn-sha["pass-through: FIX_EVIDENCE"]:::ok
  request -->|"no"| warn-request
  request -->|"yes"| bead
  bead -->|"not a bead in this repo's DB"| not-applicable
  bead -->|"read fails"| warn-read
  bead -->|"bead"| route
  route -->|"metadata.phase missing, unsafe, or not the request phase"| not-applicable
  route -->|"no stage: label"| not-applicable
  route -->|"no phase file"| not-applicable
  route -->|"any stage except dev/fix/qa (including review, land and subtask)"| not-applicable
  route -->|"phase TOML invalid or unreadable"| warn-read
  route -->|"stage:qa"| not-applicable
  route -->|"stage:dev or stage:fix"| outcome
  outcome -->|"refused"| claim
  outcome -->|"cancelled"| claim
  outcome -->|"completed"| evidence
  claim -->|"yes"| warn-claimed
  claim -->|"yes, hooked"| warn-claimed
  claim -->|"no"| accept-give-back
  evidence -->|"no block"| warn-evidence
  evidence -->|"block doesn't decode"| warn-evidence
  evidence -->|"not_reproducible (valid; skips local sha verification)"| verify
  evidence -->|"fixed sha"| verify
  verify -->|"sha not found"| warn-sha
  verify -->|"git read fails"| warn-read
  verify -->|"sha exists, or not_reproducible skips git"| closed
  closed -->|"open"| warn-not-closed
  closed -->|"in_progress"| warn-not-closed
  closed -->|"hooked"| warn-not-closed
  closed -->|"blocked"| warn-not-closed
  closed -->|"deferred"| warn-not-closed
  closed -->|"pinned"| warn-not-closed
  closed -->|"closed"| inbox
  inbox -->|"read fails"| warn-read
  inbox -->|"unread"| warn-inbox
  inbox -->|"pending ack"| warn-inbox
  inbox -->|"clear"| accept
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```