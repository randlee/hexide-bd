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
How can ADR-HXB-0004 show the dev/fix task.close decision at the required revision? The diagram must reflect `plugins/hexide-bd/diagrams/dev-fix-close.yaml` after `hxd-ajm.50`, and CI must compare the embedded Mermaid byte for byte with the Mermaid that `render.sh` produces from that YAML.

### Decision
Use `plugins/hexide-bd/diagrams/dev-fix-close.yaml` as the single source for the dev/fix task.close diagram. From that source, `render.sh` regenerates the following embedded Mermaid in the Decision of ADR-HXB-0004. The embedded diagram and the renderer’s Mermaid output must match byte for byte.

<!-- BEGIN GENERATED MERMAID -->
```mermaid
flowchart TD
  start["Typed request, this phase's dev/fix bead"]
  start --> request
  request["Request parses?"]
  outcome["Match task_op.outcome"]
  verify["Plugin verifies (evidence method: decodes typed git sha)#lt;br/#gt;lite: + stack evidence"]
  closed["Bead closed?#lt;br/#gt;No: reject, remedy"]
  inbox["Inbox clear?#lt;br/#gt;No: reject, nag"]
  claim["Caller still holds claim?#lt;br/#gt;Yes: reject, set bead open"]
  accept["Accept<br/>close the task + atm cron trigger --phase #lt;x#gt;"]
  accept_kept["Accept: Assignee kept; lead may reassign<br/>close the task + atm cron trigger --phase #lt;x#gt;"]
  invalid["refused: REQUEST_INVALID: report to the lead"]
  request -->|"no"| invalid
  request -->|"yes"| outcome
  outcome -->|"completed"| verify
  outcome -->|"refused #124; cancelled"| claim
  verify -->|" "| closed
  closed -->|" "| inbox
  inbox -->|" "| accept
  claim -->|" "| accept_kept
  style accept fill:#dcfae6,stroke:#067647
  style accept_kept fill:#dcfae6,stroke:#067647
  style invalid fill:#fde2e1,stroke:#b42318
```
<!-- END GENERATED MERMAID -->

### Rationale
Rendering the diagram from the YAML avoids keeping a second copy up to date by hand.

### Consequences
**Positive:**
- CI detects any difference between the generated and embedded Mermaid.

**Negative:**
- CI must obtain the renderer’s Mermaid output to perform the comparison.

### Alternatives Considered
#### Alternative 1: Compare the diagrams visually
**Description:**
Check whether the embedded and generated diagrams look the same.
**Why Rejected:**
Two diagrams can look the same while their Mermaid differs by a byte.
