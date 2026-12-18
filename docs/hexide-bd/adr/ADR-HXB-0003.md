# Decision: task.start hook decision diagram

**Status:** Approved  
**Version:** 0.1.0  
**Created:** 2026-12-05  
**Last Updated:** 2026-12-17  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-05  

---

## ADR-HXB-0003: task.start hook decision diagram

**Status:** Approved  

### Context

Hook rules: [hook-strategy.md](../../../plugins/hexide-bd/diagrams/hook-strategy.md).

How can `ADR-HXB-0003` carry the `task.start` decision without introducing a second source for the diagram? The single source must be `plugins/hexide-bd/diagrams/task-start.yaml`. CI must verify byte-for-byte equality between the Mermaid embedded in the ADR and the Mermaid in `plugins/hexide-bd/diagrams/task-start.md`.

Record the `task.start` hook in its own `raptor`-template ADR, `ADR-HXB-0003`. From `plugins/hexide-bd/diagrams/task-start.yaml`, `scripts/render_diagrams.py` generates the diagram in `plugins/hexide-bd/diagrams/task-start.md` and regenerates the same Mermaid embedded here as the Decision.

### Decision

```mermaid
flowchart TD
  start["task.start, hexide-bd hook"]
  start --> phase
  phase["phase is running hexide-bd?"]
  request["typed task request for a bead?"]
  bead["bead exists and can be read?"]
  route["belongs to this phase and has a stage?"]
  assignee["bead assignee is the authenticated caller?"]
  accept["pass-through"]
  not_applicable["not-applicable"]
  refused_owner["refused: TASK_NOT_ASSIGNEE"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  phase -->|"other profile"| not_applicable
  phase -->|"no or unreadable phase file (Rand 16 Dec)"| not_applicable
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

Using the same input for both destinations makes the generated hook diagram available wherever readers consult it. The CI comparison checks whether the embedded text still matches the rendering.

### Consequences

**Positive:**

- A hook diagram change can be expressed once in the YAML and reflected in both documents.

**Negative:**

- Keeping the embedded diagram current adds an ADR output for the renderer to update.

### Alternatives Considered

#### Alternative 1: Embed a one-time snapshot

**Description:**
Copy the generated Mermaid into the ADR once when creating the record.

**Why Rejected:**
After a source change, the original snapshot could differ from the current rendered diagram. Regenerating the embed carries the change into the Decision.
