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

How can readers see the phase cron decision in ADR-HXB-0005 and verify it against its source? The record uses the raptor template, and its source diagram must describe the state after hxd-ajm.50. CI compares the bytes of the Mermaid embedded in ADR-HXB-0005 with the bytes of the Mermaid rendered by render.sh from plugins/hexide-bd/diagrams/phase-cron.yaml and requires equality.

### Decision

Dedicate exactly one ADR, ADR-HXB-0005, to the phase cron. Use plugins/hexide-bd/diagrams/phase-cron.yaml as the sole source of the phase cron diagram. The decision is the embedded Mermaid below, which render.sh regenerates from that file.

<!-- BEGIN GENERATED MERMAID -->
<!-- Awaiting post-hxd-ajm.50 YAML. -->
<!-- END GENERATED MERMAID -->

### Rationale

Generating the embedded decision ties what readers see to the same source that CI renders for comparison.

### Consequences

**Positive:**
- The CI comparison detects a stale embedded diagram when its bytes differ from the current rendering.

**Negative:**
- Even a change in rendered whitespace requires an update to the embedded diagram.

### Alternatives Considered

#### Alternative 1: Link to the source diagram

**Description:**
Put a link to the YAML file in the Decision section.

**Why Rejected:**
A link alone would leave the record without the embedded decision diagram.
