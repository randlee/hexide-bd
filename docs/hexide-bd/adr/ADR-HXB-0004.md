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
  b0["Typed request, this phase's dev/fix bead<br/>No: reject, report to lead"]
  b1["Match task_op.outcome"]
  b2["completed"]
  b3["Plugin verifies<br/>lite: + stack evidence"]
  b4["Bead closed?<br/>No, and caller is assignee: reject, remedy"]
  b5["Inbox clear?<br/>No: reject, nag"]
  b6["Accept<br/>task.close + cron.trigger"]
  b7["refused | cancelled"]
  b8["Caller still holds claim?<br/>Yes: reject, set bead open"]
  b9["Accept<br/>Assignee kept; task.close + cron.trigger"]
  b0 --> b1
  b1 --> b2
  b2 --> b3
  b3 --> b4
  b4 --> b5
  b5 --> b6
  b1 --> b7
  b7 --> b8
  b8 --> b9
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
