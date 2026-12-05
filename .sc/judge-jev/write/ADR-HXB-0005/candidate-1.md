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

The phase cron needs a record of its decision diagram that stays in step with the source. ADR-HXB-0005 uses the raptor template. The source diagram must reflect the state after hxd-ajm.50. CI checks that the embedded Mermaid in ADR-HXB-0005 is byte-equal to the Mermaid that render.sh renders from plugins/hexide-bd/diagrams/phase-cron.yaml.

### Decision

ADR-HXB-0005 is the sole ADR dedicated to the phase cron. The diagram’s sole source is plugins/hexide-bd/diagrams/phase-cron.yaml. From that file, render.sh regenerates the Mermaid embedded below. That diagram is the decision.

<!-- BEGIN GENERATED MERMAID -->
<!-- Awaiting post-hxd-ajm.50 YAML. -->
<!-- END GENERATED MERMAID -->

### Rationale

Rendering the decision from the source keeps the phase cron transitions in one place.

### Consequences

**Positive:**
- Readers can see the phase cron diagram in its decision record.

**Negative:**
- A change to the source that changes the diagram requires regenerating the embedded Mermaid.

### Alternatives Considered

#### Alternative 1: Maintain the ADR diagram by hand

**Description:**
Copy the phase cron diagram into the record and maintain the copy by hand.

**Why Rejected:**
Separate edits could leave readers with a diagram that differs from the source.
