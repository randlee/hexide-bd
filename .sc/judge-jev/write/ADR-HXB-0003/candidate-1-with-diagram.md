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

Readers need the decision diagram for the `task.start` hook in its architecture record. The diagram must come from the version of `plugins/hexide-bd/diagrams/task-start.yaml` after `hxd-ajm.50`. CI must check that the Mermaid in `ADR-HXB-0003` equals the Mermaid in `plugins/hexide-bd/diagrams/task-start.md` byte for byte.

### Decision

Use `ADR-HXB-0003` as the dedicated `raptor`-template ADR for the `task.start` hook. Use `plugins/hexide-bd/diagrams/task-start.yaml` as the single source of its decision diagram. Embed the generated Mermaid in this Decision. `render.sh` regenerates the embedded Mermaid from `plugins/hexide-bd/diagrams/task-start.yaml`.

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

Rendering both copies from the same diagram data lets a reader follow the hook in the ADR and lets CI check the exact bytes against the rendered Markdown.

### Consequences

**Positive:**

- Readers can inspect the generated hook decision directly in its ADR.

**Negative:**

- A change to the source diagram that changes the Mermaid requires regenerating the embedded copy.

### Alternatives Considered

#### Alternative 1: Link to the rendered diagram

**Description:**
Put a link to `plugins/hexide-bd/diagrams/task-start.md` in the Decision.

**Why Rejected:**
A link alone leaves the Decision without the generated Mermaid readers need there.
