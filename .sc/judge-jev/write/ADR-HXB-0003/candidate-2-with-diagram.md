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

The `task.start` hook needs a decision record that shows which diagram governs its behavior. Its diagram must reflect `plugins/hexide-bd/diagrams/task-start.yaml` as it stands after `hxd-ajm.50`. Even a one-byte difference between the Mermaid in the record and the rendered Markdown would violate the required agreement.

### Decision

Dedicate `ADR-HXB-0003`, using the `raptor` template, to the `task.start` hook. This Decision embeds the Mermaid that `render.sh` regenerates from the single source of the hook diagram, `plugins/hexide-bd/diagrams/task-start.yaml`.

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

CI compares the Mermaid in `ADR-HXB-0003` with the Mermaid in `plugins/hexide-bd/diagrams/task-start.md` and fails the check if any byte differs.

### Rationale

Generating the Decision from the authoritative YAML keeps the choice of hook transitions in one place. Comparing the rendered contents reveals drift even when two flowcharts look alike.

### Consequences

**Positive:**

- Readers of either file see the same hook diagram when CI passes.

**Negative:**

- Changes to the rendered diagram require updating the generated Mermaid in two places.

### Alternatives Considered

#### Alternative 1: Compare the rendered appearance

**Description:**
Check whether the two diagrams look identical.

**Why Rejected:**
Differences in the underlying Mermaid can leave the visible diagram unchanged, so an appearance check cannot establish byte equality.
