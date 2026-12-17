# Decision: task.assign decision diagram

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-16  
**Last Updated:** 2026-12-16  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-16  

---

## ADR-HXB-0007: task.assign decision diagram

**Status:** Draft  

### Context

Hook rules: [hook-strategy.md](../../../plugins/hexide-bd/diagrams/hook-strategy.md).
How can ADR-HXB-0007 show the task.assign decision at the required revision? The diagram must reflect `plugins/hexide-bd/diagrams/task-assign.yaml`, and CI must compare the embedded Mermaid byte for byte with the Mermaid that `scripts/render_diagrams.py` produces from that YAML.

Use `plugins/hexide-bd/diagrams/task-assign.yaml` as the single source for the task.assign diagram. From that source, `scripts/render_diagrams.py` regenerates the following embedded Mermaid in the Decision of ADR-HXB-0007. The embedded diagram and the renderer’s Mermaid output must match byte for byte.

### Decision

```mermaid
flowchart TD
  start["task.assign, hexide-bd hook"]
  start --> phase
  phase["phase is running hexide-bd?"]
  request["typed task request for a bead?"]
  bead["bead exists and can be read?"]
  route["belongs to this phase and has a stage?"]
  assignee["bead assignee is the assign target?"]
  accept["pass-through"]
  not_applicable["not-applicable"]
  refused_owner["refused: TASK_NOT_ASSIGNEE"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  phase -->|"other profile"| not_applicable
  phase -->|"no phase file"| not_applicable
  phase -->|"yes"| request
  request -->|"no"| not_applicable
  request -->|"yes"| bead
  bead -->|"not found"| not_applicable
  bead -->|"read fails"| refused_read
  bead -->|"yes"| route
  route -->|"other phase"| not_applicable
  route -->|"no stage"| not_applicable
  route -->|"yes"| assignee
  assignee -->|"different"| refused_owner
  assignee -->|"unassigned"| refused_owner
  assignee -->|"yes"| accept
  style accept fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style refused_owner fill:#fde2e1,stroke:#b42318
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
