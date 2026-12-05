# Decision: task.start hook decision diagram

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-05  
**Last Updated:** 2026-12-05  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-05  

---

## ADR-HXB-0003: task.start hook decision diagram

**Status:** Draft  

### Context

How can `ADR-HXB-0003` carry the `task.start` decision without introducing a second source for the diagram? The single source must be `plugins/hexide-bd/diagrams/task-start.yaml` in its version after `hxd-ajm.50`. CI must verify byte-for-byte equality between the Mermaid embedded in the ADR and the Mermaid in `plugins/hexide-bd/diagrams/task-start.md`.

### Decision

Record the `task.start` hook in its own `raptor`-template ADR, `ADR-HXB-0003`. From `plugins/hexide-bd/diagrams/task-start.yaml`, `render.sh` generates the diagram in `plugins/hexide-bd/diagrams/task-start.md` and regenerates the same Mermaid embedded here as the Decision.

<!-- BEGIN GENERATED MERMAID -->
```mermaid
flowchart TD
  start(["task.start, hexide-bd hook"]) --> request
  request{"typed task start request?"}
  bead{"bead exists and can be read?"}
  route{"belongs to this phase and has a stage?"}
  assignee{"bead assignee equals the authenticated caller?"}
  accept["pass-through"]:::ok
  not-applicable["not-applicable"]:::na
  warn-owner["pass-through: TASK_NOT_ASSIGNEE"]:::ok
  warn-read["pass-through: CACHE_UNAVAILABLE"]:::ok
  warn-request["pass-through: REQUEST_INVALID"]:::ok
  request -->|"no"| warn-request
  request -->|"yes"| bead
  bead -->|"not found"| not-applicable
  bead -->|"read fails"| warn-read
  bead -->|"yes"| route
  route -->|"other phase"| not-applicable
  route -->|"no phase file"| not-applicable
  route -->|"no stage"| not-applicable
  route -->|"yes"| assignee
  assignee -->|"different"| warn-owner
  assignee -->|"unassigned"| warn-owner
  assignee -->|"yes"| accept
  classDef refused fill:#fde2e1,stroke:#b42318
  classDef ok fill:#dcfae6,stroke:#067647
  classDef na fill:#eaecf0,stroke:#475467
```
<!-- END GENERATED MERMAID -->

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
