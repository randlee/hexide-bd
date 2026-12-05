# Decision: Dev/fix task.close decision diagram

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-05  
**Last Updated:** 2026-12-05  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-05  

---

## ADR-HXB-0004: Dev/fix task.close decision diagram

**Status:** Draft  

### Context
Which diagram should record the dev/fix task.close decision? ADR-HXB-0004 must use the version of `plugins/hexide-bd/diagrams/dev-fix-close.yaml` after `hxd-ajm.50`. CI checks that the embedded Mermaid is byte-equal to the Mermaid that `render.sh` produces from that file.

### Decision
The decision of ADR-HXB-0004 is the generated Mermaid for the dev/fix task.close hook, embedded below. Its single source is `plugins/hexide-bd/diagrams/dev-fix-close.yaml`. Running `render.sh` regenerates the Mermaid in ADR-HXB-0004 from that file.

<!-- BEGIN GENERATED MERMAID -->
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
<!-- END GENERATED MERMAID -->

### Rationale
Generating the embedded Mermaid from the YAML avoids maintaining a second copy by hand.

### Consequences
**Positive:**
- A reader can follow the dev/fix task.close decision in ADR-HXB-0004.

**Negative:**
- When a YAML change alters the diagram, the embedded Mermaid requires regeneration.

### Alternatives Considered
#### Alternative 1: Link to the YAML
**Description:**
Put a link to the YAML in place of the decision diagram.
**Why Rejected:**
A link would leave ADR-HXB-0004 without the required embedded Mermaid.
