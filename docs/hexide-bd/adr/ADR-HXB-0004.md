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
How can ADR-HXB-0004 show the dev/fix task.close decision at the required revision? The diagram must reflect `plugins/hexide-bd/diagrams/dev-fix-close.yaml` after `hxd-ajm.50`, and CI must compare the embedded Mermaid byte for byte with the Mermaid that `render.sh` produces from that YAML.

### Decision
Use `plugins/hexide-bd/diagrams/dev-fix-close.yaml` as the single source for the dev/fix task.close diagram. From that source, `render.sh` regenerates the following embedded Mermaid in the Decision of ADR-HXB-0004. The embedded diagram and the renderer’s Mermaid output must match byte for byte.

<!-- BEGIN GENERATED MERMAID -->
```mermaid
flowchart TD
  start["task.close (dev/fix), hexide-bd hook"]
  start --> request
  request["stdin deserializes to a typed close request?"]
  bead["read the bead"]
  route["this phase's dev/fix bead?"]
  outcome["task_op.outcome?"]
  claim["caller still holds the claim (in_progress or hooked, assignee = caller)?"]
  evidence["report carries one typed fix evidence block (fixed sha or not_reproducible)?"]
  verify["fixed sha exists in the repo (not_reproducible skips)?"]
  closed["bead closed?"]
  inbox["caller's inbox clear?"]
  accept["handled<br/>task.close + cron.trigger"]
  accept_give_back["pass-through"]
  not_applicable["not-applicable"]
  warn_claimed["pass-through: BEAD_STILL_CLAIMED"]
  warn_evidence["pass-through: FIX_EVIDENCE"]
  warn_inbox["pass-through: INBOX_NOT_CLEAR"]
  warn_not_closed["pass-through: BEAD_NOT_CLOSED"]
  warn_read["pass-through: CACHE_UNAVAILABLE"]
  warn_request["pass-through: REQUEST_INVALID"]
  warn_sha["pass-through: FIX_EVIDENCE"]
  request -->|"no"| warn_request
  request -->|"yes"| bead
  bead -->|"not a bead in this repo's DB"| not_applicable
  bead -->|"read fails"| warn_read
  bead -->|"bead"| route
  route -->|"metadata.phase missing, unsafe, or not the request phase"| not_applicable
  route -->|"no stage: label"| not_applicable
  route -->|"no phase file"| not_applicable
  route -->|"any stage except dev/fix/qa (including review, land and subtask)"| not_applicable
  route -->|"phase TOML invalid or unreadable"| warn_read
  route -->|"stage:qa"| not_applicable
  route -->|"stage:dev or stage:fix"| outcome
  outcome -->|"refused"| claim
  outcome -->|"cancelled"| claim
  outcome -->|"completed"| evidence
  claim -->|"yes"| warn_claimed
  claim -->|"yes, hooked"| warn_claimed
  claim -->|"no"| accept_give_back
  evidence -->|"no block"| warn_evidence
  evidence -->|"block doesn't decode"| warn_evidence
  evidence -->|"not_reproducible (valid; skips local sha verification)"| verify
  evidence -->|"fixed sha"| verify
  verify -->|"sha not found"| warn_sha
  verify -->|"git read fails"| warn_read
  verify -->|"sha exists, or not_reproducible skips git"| closed
  closed -->|"open"| warn_not_closed
  closed -->|"in_progress"| warn_not_closed
  closed -->|"hooked"| warn_not_closed
  closed -->|"blocked"| warn_not_closed
  closed -->|"deferred"| warn_not_closed
  closed -->|"pinned"| warn_not_closed
  closed -->|"closed"| inbox
  inbox -->|"read fails"| warn_read
  inbox -->|"unread"| warn_inbox
  inbox -->|"pending ack"| warn_inbox
  inbox -->|"clear"| accept
  style accept fill:#dcfae6,stroke:#067647
  style accept_give_back fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style warn_claimed fill:#dcfae6,stroke:#067647
  style warn_evidence fill:#dcfae6,stroke:#067647
  style warn_inbox fill:#dcfae6,stroke:#067647
  style warn_not_closed fill:#dcfae6,stroke:#067647
  style warn_read fill:#dcfae6,stroke:#067647
  style warn_request fill:#dcfae6,stroke:#067647
  style warn_sha fill:#dcfae6,stroke:#067647
```
<!-- END GENERATED MERMAID -->

### Rationale
Rendering the diagram from the YAML avoids keeping a second copy up to date by hand.

### Consequences
**Positive:**
- CI detects any difference between the generated and embedded Mermaid.

**Negative:**
- CI must obtain the renderer’s Mermaid output to perform the comparison.

### Alternatives Considered
#### Alternative 1: Compare the diagrams visually
**Description:**
Check whether the embedded and generated diagrams look the same.
**Why Rejected:**
Two diagrams can look the same while their Mermaid differs by a byte.
