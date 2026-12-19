# Decision: Dev/fix task.close decision diagram

**Status:** Approved  
**Version:** 0.1.0  
**Created:** 2026-12-05  
**Last Updated:** 2026-12-17  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-05  

---

## ADR-HXB-0004: Dev/fix task.close decision diagram

**Status:** Approved  

### Context
Hook rules: [hook-strategy.md](../../../plugins/hexide-bd/diagrams/hook-strategy.md).

How can ADR-HXB-0004 show the dev/fix task.close decision at the required revision? The diagram must reflect `plugins/hexide-bd/diagrams/dev-fix-close.yaml`, and CI must compare the embedded Mermaid byte for byte with the Mermaid that `scripts/render_diagrams.py` produces from that YAML.

A completed dev/fix task close carries exactly one evidence form: `fixed`, `not_reproducible`, or `declined` (the architect’s ruling on a reproduced and measured fix).

Use `plugins/hexide-bd/diagrams/dev-fix-close.yaml` as the single source for the dev/fix task.close diagram. From that source, `scripts/render_diagrams.py` regenerates the following embedded Mermaid in the Decision of ADR-HXB-0004. The embedded diagram and the renderer’s Mermaid output must match byte for byte.

### Decision

```mermaid
flowchart TD
  start["task.close (dev/fix)"]
  start --> verify
  verify["profile verify_dev_evidence passes?"]
  certify["Certified close skips bead state?"]
  closed["bead closed? (only the assignee is rejected; Rand 5 Dec)"]
  inbox["caller's inbox clear?"]
  accept["handled<br/>task.close + cron.trigger"]
  refused_inbox["refused: INBOX_NOT_CLEAR"]
  refused_not_closed["refused: BEAD_NOT_CLOSED"]
  refused_plugin["refused: FIX_EVIDENCE"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  verify -->|"refusal"| refused_plugin
  verify -->|"git cannot be read"| refused_read
  verify -->|"none"| certify
  verify -->|"certified git cannot be read"| refused_read
  certify -->|"valid"| inbox
  certify -->|"absent"| closed
  closed -->|"open, caller is assignee"| refused_not_closed
  closed -->|"in_progress, caller is assignee"| refused_not_closed
  closed -->|"hooked, caller is assignee"| refused_not_closed
  closed -->|"blocked, caller is assignee"| refused_not_closed
  closed -->|"deferred, caller is assignee"| refused_not_closed
  closed -->|"pinned, caller is assignee"| refused_not_closed
  closed -->|"not closed, caller is not assignee"| inbox
  closed -->|"closed"| inbox
  inbox -->|"read fails"| refused_read
  inbox -->|"unread"| refused_inbox
  inbox -->|"pending ack"| refused_inbox
  inbox -->|"clear"| accept
  style accept fill:#dcfae6,stroke:#067647
  style refused_inbox fill:#fde2e1,stroke:#b42318
  style refused_not_closed fill:#fde2e1,stroke:#b42318
  style refused_plugin fill:#fde2e1,stroke:#b42318
  style refused_read fill:#fde2e1,stroke:#b42318
```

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
