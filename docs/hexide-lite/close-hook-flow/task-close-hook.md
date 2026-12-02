# hexide-lite-task-close-hook: close-hook flow

Rendered by sc-compose from `task-close-hook.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start(["hexide-lite-task-close-hook"]) --> parse
  parse{"stdin parses as HookRequest?"}
  bead{"read the bead"}
  phase{"read the phase file"}
  chain{"read the parent chain"}
  owns{"profile is hexide-lite and chain reaches the phase root?"}
  closed{"bead status is closed?"}
  inbox{"caller's inbox clear?"}
  accepted["pass-through"]:::ok
  not-applicable["not-applicable"]:::na
  refused-inbox["refused: INBOX_NOT_CLEAR"]:::refused
  refused-not-closed["refused: BEAD_NOT_CLOSED"]:::refused
  refused-read["refused: CACHE_UNAVAILABLE"]:::refused
  refused-request["refused: REQUEST_INVALID"]:::refused
  parse -->|"malformed"| refused-request
  parse -->|"valid"| bead
  bead -->|"task id is not a bead"| not-applicable
  bead -->|"read fails"| refused-read
  bead -->|"bead"| phase
  phase -->|"read fails"| refused-read
  phase -->|"phase"| chain
  chain -->|"read fails"| refused-read
  chain -->|"chain"| owns
  owns -->|"other profile"| not-applicable
  owns -->|"chain misses root"| not-applicable
  owns -->|"yes"| closed
  closed -->|"open"| refused-not-closed
  closed -->|"in_progress"| refused-not-closed
  closed -->|"blocked"| refused-not-closed
  closed -->|"closed"| inbox
  inbox -->|"read fails"| refused-read
  inbox -->|"unread #gt; 0"| refused-inbox
  inbox -->|"pending ack #gt; 0"| refused-inbox
  inbox -->|"clear"| accepted
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```