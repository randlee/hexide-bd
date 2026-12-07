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

The phase cron diagram needs a home where readers can find the decision and trust that it matches the source. ADR-HXB-0005 uses the raptor template, and plugins/hexide-bd/diagrams/cron.yaml must reflect the state after hxd-ajm.50. CI must check that the Mermaid embedded in ADR-HXB-0005 is byte-equal to the Mermaid rendered from that file by render.sh.

### Decision

ADR-HXB-0005 is the one ADR dedicated to the phase cron. Its decision is the Mermaid embedded here, which render.sh regenerates from the sole source of the phase cron diagram, plugins/hexide-bd/diagrams/cron.yaml.

<!-- BEGIN GENERATED MERMAID -->
```mermaid
flowchart TD
  b0["Read bd cache once<br/>Fails: end the tick, no report"]
  b1["fails"]
  b2["none"]
  b3["ok"]
  b4["Close pass<br/>no open child, no open blocker"]
  b5["yes"]
  b6["Close parent<br/>bd.close"]
  b7["open blocker | open child | not a parent"]
  b8["Assign pass<br/>ready beads, by priority"]
  b9["no"]
  b10["none"]
  b11["yes"]
  b12["Under 2x max open?<br/>max open read from atm"]
  b13["at cap"]
  b14["none"]
  b15["under"]
  b16["Assign<br/>task.assign"]
  b0 --> b1
  b1 --> b2
  b0 --> b3
  b3 --> b4
  b4 --> b5
  b5 --> b6
  b4 --> b7
  b7 --> b8
  b8 --> b9
  b9 --> b10
  b8 --> b11
  b11 --> b12
  b12 --> b13
  b13 --> b14
  b12 --> b15
  b15 --> b16
```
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
