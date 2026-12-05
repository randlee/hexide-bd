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
Which diagram should record the dev/fix task.close decision? ADR-HXB-0004 must use the version of `plugins/hexide-bd/diagrams/dev-fix-close.yaml` after `hxd-ajm.50`. CI checks that the embedded Mermaid is byte-equal to the Mermaid that `render.sh` produces from that file.

### Decision
The decision of ADR-HXB-0004 is the generated Mermaid for the dev/fix task.close hook, embedded below. Its single source is `plugins/hexide-bd/diagrams/dev-fix-close.yaml`. Running `render.sh` regenerates the Mermaid in ADR-HXB-0004 from that file.

<!-- BEGIN GENERATED MERMAID -->
<!-- Awaiting post-hxd-ajm.50 YAML. -->
<!-- END GENERATED MERMAID -->

### Rationale
Generating the embedded Mermaid from the YAML avoids maintaining a second copy by hand.

### Consequences
**Positive:**
- A reader can follow the dev/fix task.close decision in ADR-HXB-0004.

**Negative:**
- When a YAML change alters the diagram, the embedded Mermaid requires regeneration.

### Alternatives Considered
#### Alternative 1: Link to the YAML
**Description:**
Put a link to the YAML in place of the decision diagram.
**Why Rejected:**
A link would leave ADR-HXB-0004 without the required embedded Mermaid.
