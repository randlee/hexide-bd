# hexide-lite task.close (qa): close-hook flow

Rendered by sc-compose from `qa-close.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["hexide-lite task.close (qa)"]) --> request
  request{"stdin deserializes to a typed close request?"}
  bead{"read the bead"}
  route{"hexide-lite bead under the phase root; which kind?"}
  verdict{"report carries one typed verdict (PASS or FINDINGS, sha)?"}
  closed{"bead closed?"}
  inbox{"caller's inbox clear?"}
  next{"caller's next ready hexide-lite bead?"}
  assign["handled<br/>atm task assign #lt;caller#gt; #lt;next bead#gt;"]:::ok
  denied-inbox["refused: INBOX_NOT_CLEAR"]:::refused
  dev-fix-flow["see dev-fix-close"]:::ok
  done["pass-through"]:::ok
  not-applicable["not-applicable"]:::na
  refused-not-closed["refused: BEAD_NOT_CLOSED"]:::refused
  refused-read["refused: CACHE_UNAVAILABLE"]:::refused
  refused-request["refused: REQUEST_INVALID"]:::refused
  refused-verdict["refused: QA_VERDICT"]:::refused
  request -->|"no"| refused-request
  request -->|"outcome refused or cancelled"| done
  request -->|"completed"| bead
  bead -->|"task id is not a bead in this repo's DB"| not-applicable
  bead -->|"read fails"| refused-read
  bead -->|"bead"| route
  route -->|"no stage: label, or no phase file for metadata.phase under cwd"| not-applicable
  route -->|"stage:dev or stage:fix"| dev-fix-flow
  route -->|"read fails"| refused-read
  route -->|"stage:qa"| verdict
  verdict -->|"no verdict block"| refused-verdict
  verdict -->|"block doesn't decode"| refused-verdict
  verdict -->|"FINDINGS"| closed
  verdict -->|"PASS"| closed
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