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
<!-- Awaiting post-hxd-ajm.50 YAML. -->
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
