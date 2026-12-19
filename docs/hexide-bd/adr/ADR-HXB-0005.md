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

The phase cron diagram needs a home where readers can find the decision and trust that it matches the source. ADR-HXB-0005 uses the raptor template, and plugins/hexide-bd/diagrams/cron.yaml must reflect the state after hxd-ajm.50. CI must check that the Mermaid embedded in ADR-HXB-0005 is byte-equal to the Mermaid rendered from that file by scripts/render_diagrams.py.

ADR-HXB-0005 is the one ADR dedicated to the phase cron. Its decision is the Mermaid embedded here, which scripts/render_diagrams.py regenerates from the sole source of the phase cron diagram, plugins/hexide-bd/diagrams/cron.yaml.

### Decision

```mermaid
flowchart TD
  start["cron (one tick)"]
  start --> stop_request
  stop_request["cron.stop?"]
  profile["installed lite or swarm profile?"]
  cache["live bd list / bd ready succeed? (Rand 18:44)"]
  phase["bead belongs to this phase?"]
  parent["closable parent (profile close_types, no assignee) with no open child and no open blocker?"]
  ready["ready: open, blockers closed, no open ATM task?"]
  template["poured assignment template present?"]
  roster["named assignee on the ATM roster?"]
  worktree["wave branch worktree found (or no branch lookup needed)?"]
  load["assignee under 2x max open (read from atm)?"]
  assign["action<br/>task.assign"]
  close["action<br/>bd.close"]
  done["none"]
  failed["none"]
  stopped["none"]
  stop_request -->|"stop"| stopped
  stop_request -->|"tick"| profile
  profile -->|"swarm"| cache
  profile -->|"lite"| cache
  cache -->|"fails"| failed
  cache -->|"ok"| phase
  phase -->|"other phase"| done
  phase -->|"this phase"| parent
  parent -->|"yes"| close
  parent -->|"type not in close_types, or assigned"| ready
  parent -->|"open blocker"| ready
  parent -->|"open child"| ready
  parent -->|"not a parent"| ready
  ready -->|"no"| done
  ready -->|"yes"| template
  template -->|"no template"| done
  template -->|"present"| roster
  roster -->|"assignee not on roster"| done
  roster -->|"on roster"| load
  worktree -->|"missing"| done
  worktree -->|"found or no branch"| assign
  load -->|"at cap"| done
  load -->|"under"| worktree
  style assign fill:#dcfae6,stroke:#067647
  style close fill:#dcfae6,stroke:#067647
  style done fill:#dcfae6,stroke:#067647
  style failed fill:#dcfae6,stroke:#067647
  style stopped fill:#dcfae6,stroke:#067647
```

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
