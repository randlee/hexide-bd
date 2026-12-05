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
ADR-HXB-0004 needs to show which dev/fix task.close decision applies after `hxd-ajm.50`. The diagram must use the version of `plugins/hexide-bd/diagrams/dev-fix-close.yaml` after that change. CI verifies that the Mermaid in ADR-HXB-0004 and the Mermaid that `render.sh` produces from that version are byte-equal.

### Decision
For dev/fix task.close, `render.sh` uses the diagram’s single source, `plugins/hexide-bd/diagrams/dev-fix-close.yaml`, to regenerate the Mermaid embedded below as the decision of ADR-HXB-0004.

<!-- BEGIN GENERATED MERMAID -->
<!-- Awaiting post-hxd-ajm.50 YAML. -->
<!-- END GENERATED MERMAID -->

### Rationale
Generating the embedded Mermaid avoids maintaining a second copy of the diagram by hand.

### Consequences
**Positive:**
- Readers can see the diagram for the required revision in the decision itself.

**Negative:**
- A change to the source that alters the Mermaid also requires an update to ADR-HXB-0004.

### Alternatives Considered
#### Alternative 1: Pin the diagram to an earlier revision
**Description:**
Generate the embedded diagram from the YAML revision immediately before `hxd-ajm.50`.
**Why Rejected:**
That revision predates the required dev/fix task.close decision.
