# Decision: QA task.close decision diagram

**Status:** Approved  
**Version:** 0.1.0  
**Created:** 2026-12-07  
**Last Updated:** 2026-12-17  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-07  

---

## ADR-HXB-0006: QA task.close decision diagram

**Status:** Approved  

### Context
Hook rules: [hook-strategy.md](../../../plugins/hexide-bd/diagrams/hook-strategy.md).

How can ADR-HXB-0006 show the QA task.close decision at the required revision? The diagram must reflect `plugins/hexide-bd/diagrams/qa-close.yaml`, and CI must compare the embedded Mermaid byte for byte with the Mermaid that `scripts/render_diagrams.py` produces from that YAML.

Use `plugins/hexide-bd/diagrams/qa-close.yaml` as the single source for the QA task.close diagram. From that source, `scripts/render_diagrams.py` regenerates the following embedded Mermaid in the Decision of ADR-HXB-0006. The embedded diagram and the renderer’s Mermaid output must match byte for byte.

### Decision

```mermaid
flowchart TD
  start["task.close (qa)"]
  start --> certify
  certify["Certified close skips finding records and bead state?"]
  findings["profile verify_qa_findings passes?"]
  closed["bead closed? (only the assignee is rejected)"]
  inbox["caller's inbox clear?"]
  accept["handled<br/>task.close + cron.trigger"]
  refused_findings["refused: FINDINGS_NOT_POURED"]
  refused_inbox["refused: INBOX_NOT_CLEAR"]
  refused_not_closed["refused: BEAD_NOT_CLOSED"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  certify -->|"valid; shape already validated"| inbox
  certify -->|"absent"| findings
  findings -->|"a listed id is not a stage:finding bead"| refused_findings
  findings -->|"a listed finding's parent is not the phase root"| refused_findings
  findings -->|"every listed id is a stage:finding bead"| closed
  findings -->|"no findings"| closed
  findings -->|"findings audit: a listed finding is closed"| refused_findings
  findings -->|"findings audit: every listed finding is open"| closed
  closed -->|"open, caller is assignee"| refused_not_closed
  closed -->|"in_progress, caller is assignee"| refused_not_closed
  closed -->|"hooked, caller is assignee"| refused_not_closed
  closed -->|"blocked, caller is assignee"| refused_not_closed
  closed -->|"deferred, caller is assignee"| refused_not_closed
  closed -->|"pinned, caller is assignee"| refused_not_closed
  closed -->|"closed, or caller is not assignee"| inbox
  inbox -->|"read fails"| refused_read
  inbox -->|"unread"| refused_inbox
  inbox -->|"pending ack"| refused_inbox
  inbox -->|"clear"| accept
  style accept fill:#dcfae6,stroke:#067647
  style refused_findings fill:#fde2e1,stroke:#b42318
  style refused_inbox fill:#fde2e1,stroke:#b42318
  style refused_not_closed fill:#fde2e1,stroke:#b42318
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
