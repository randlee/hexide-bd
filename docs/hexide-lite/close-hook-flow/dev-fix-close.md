# hexide-lite task.close (dev/fix): close-hook flow

Rendered by sc-compose from `dev-fix-close.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["hexide-lite task.close (dev/fix)"]) --> request
  request{"stdin deserializes to a typed close request?"}
  bead{"read the bead"}
  route{"hexide-lite bead under the phase root; which kind?"}
  evidence{"report carries one typed fix evidence (fixed sha, or not_reproducible)?"}
  closed{"bead closed?"}
  inbox{"caller's inbox clear?"}
  next{"caller's next ready hexide-lite bead?"}
  assign["handled<br/>atm task assign #lt;caller#gt; #lt;next bead#gt;"]:::ok
  denied-inbox["refused: INBOX_NOT_CLEAR"]:::refused
  done["pass-through"]:::ok
  not-applicable["not-applicable"]:::na
  qa-flow["see qa-close"]:::ok
  refused-evidence["refused: FIX_EVIDENCE (proposed)"]:::refused
  refused-not-closed["refused: BEAD_NOT_CLOSED"]:::refused
  refused-read["refused: CACHE_UNAVAILABLE"]:::refused
  refused-request["refused: REQUEST_INVALID"]:::refused
  request -->|"no"| refused-request
  request -->|"outcome refused or cancelled"| done
  request -->|"completed"| bead
  bead -->|"task id is not a bead in this repo's DB"| not-applicable
  bead -->|"read fails"| refused-read
  bead -->|"bead"| route
  route -->|"no stage: label, or no phase file for metadata.phase under cwd"| not-applicable
  route -->|"stage:qa"| qa-flow
  route -->|"read fails"| refused-read
  route -->|"stage:dev or stage:fix"| evidence
  evidence -->|"no evidence block"| refused-evidence
  evidence -->|"block doesn't decode"| refused-evidence
  evidence -->|"not_reproducible"| closed
  evidence -->|"fixed sha"| closed
  closed -->|"open"| refused-not-closed
  closed -->|"in_progress"| refused-not-closed
  closed -->|"closed"| inbox
  inbox -->|"read fails"| refused-read
  inbox -->|"unread"| denied-inbox
  inbox -->|"pending ack"| denied-inbox
  inbox -->|"clear"| next
  next -->|"read fails"| refused-read
  next -->|"none"| done
  next -->|"already queued for the caller"| done
  next -->|"one"| assign
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```