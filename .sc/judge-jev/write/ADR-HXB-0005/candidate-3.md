# Decision: Phase cron decision diagram

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-12-05  
**Last Updated:** 2026-12-05  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-05  

---

## ADR-HXB-0005: Phase cron decision diagram

**Status:** Draft  

### Context

The phase cron diagram needs a home where readers can find the decision and trust that it matches the source. ADR-HXB-0005 uses the raptor template, and plugins/hexide-bd/diagrams/phase-cron.yaml must reflect the state after hxd-ajm.50. CI must check that the Mermaid embedded in ADR-HXB-0005 is byte-equal to the Mermaid rendered from that file by render.sh.

### Decision

ADR-HXB-0005 is the one ADR dedicated to the phase cron. Its decision is the Mermaid embedded here, which render.sh regenerates from the sole source of the phase cron diagram, plugins/hexide-bd/diagrams/phase-cron.yaml.

<!-- BEGIN GENERATED MERMAID -->
<!-- Awaiting post-hxd-ajm.50 YAML. -->
<!-- END GENERATED MERMAID -->

### Rationale

Embedding the rendering lets a reader inspect the decision in the record and trace it back to its source.

### Consequences

**Positive:**
- Readers and CI can use the same embedded diagram to inspect and verify the decision.

**Negative:**
- Keeping the record current requires a regeneration whenever a source edit changes the rendered diagram.

### Alternatives Considered

#### Alternative 1: Describe the tick in prose

**Description:**
Write a narrative of one phase cron tick as the decision.

**Why Rejected:**
The narrative would introduce a second account of the transitions that the diagram source already specifies.
