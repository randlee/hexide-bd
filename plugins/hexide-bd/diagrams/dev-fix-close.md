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
  denied-inbox["refused: INBOX_NOT_CLEAR"]:::refused
  not-applicable["not-applicable"]:::na
  refused-claimed["refused: BEAD_STILL_CLAIMED"]:::refused
  refused-evidence["refused: FIX_EVIDENCE"]:::refused
  refused-not-closed["refused: BEAD_NOT_CLOSED"]:::refused
  refused-read["refused: CACHE_UNAVAILABLE"]:::refused
  refused-request["refused: REQUEST_INVALID"]:::refused
  refused-sha["refused: FIX_EVIDENCE"]:::refused
  request -->|"no"| refused-request
  request -->|"yes"| bead
  bead -->|"not a bead in this repo's DB"| not-applicable
  bead -->|"read fails"| refused-read
  bead -->|"bead"| route
  route -->|"metadata.phase missing, unsafe, or not the request phase"| not-applicable
  route -->|"no stage: label"| not-applicable
  route -->|"no phase file"| not-applicable
  route -->|"any stage except dev/fix/qa (including review, land and subtask)"| not-applicable
  route -->|"phase TOML invalid or unreadable (except FileNotFoundError)"| refused-read
  route -->|"stage:qa"| not-applicable
  route -->|"stage:dev or stage:fix"| outcome
  outcome -->|"refused"| claim
  outcome -->|"cancelled"| claim
  outcome -->|"completed"| evidence
  claim -->|"yes"| refused-claimed
  claim -->|"yes, hooked"| refused-claimed
  claim -->|"no"| accept-give-back
  evidence -->|"no block"| refused-evidence
  evidence -->|"block doesn't decode"| refused-evidence
  evidence -->|"not_reproducible (valid; skips local sha verification)"| verify
  evidence -->|"fixed sha"| verify
  verify -->|"sha not found"| refused-sha
  verify -->|"git read fails"| refused-read
  verify -->|"sha exists, or not_reproducible skips git"| closed
  closed -->|"open"| refused-not-closed
  closed -->|"in_progress"| refused-not-closed
  closed -->|"hooked"| refused-not-closed
  closed -->|"blocked"| refused-not-closed
  closed -->|"deferred"| refused-not-closed
  closed -->|"pinned"| refused-not-closed
  closed -->|"closed"| inbox
  inbox -->|"read fails"| refused-read
  inbox -->|"unread"| denied-inbox
  inbox -->|"pending ack"| denied-inbox
  inbox -->|"clear"| accept
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```