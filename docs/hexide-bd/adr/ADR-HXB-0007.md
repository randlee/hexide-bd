# Decision: task.assign decision diagram

**Status:** Proposed  
**Version:** 0.1.0  
**Created:** 2026-12-16  
**Last Updated:** 2026-12-16  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-16  

---

## ADR-HXB-0007: task.assign decision diagram

**Status:** Proposed  

### Context

Hook rules: [hook-strategy.md](../../../plugins/hexide-bd/diagrams/hook-strategy.md).

What must the hexide-bd `task.assign` hook check, and when must it stay out of the way? Forces:

- Rand, 16 Dec: "task assign would verify that bd and task agree. longer term (once bd cache is working) we could do more verification and set bd properties offloading work from agent."
- Rand, 16 Dec: "is the first gate for the hook: 'is phase running hexide-bd'. i.e. if phase is running atm-bd-lite, the hook should be passive (N/A). if the phase is started/running, AND request was typed THEN we do further analysis. if we block non-typed request, that would disallow any NON phase task which would block phase-lead from assigning a 'clean up x' before starting the next sprint, which I think is problematic."
- Rand, 16 Dec: a mismatch between the bead assignee and the assign target is refused.
- Hook strategy: gates run in order (phase running hexide-bd, typed bead request, one `bd show`, this phase and a stage label, then the hook's own decision); a refusal is returned to the caller, never a stderr-only warning; a hook call makes at most one `bd show`.
- Known limitation: atm-bd does not supply the target's team ([atm-bd#449](https://github.com/randlee/atm-bd/issues/449)). Until it does, a bare assign target is treated as the hook's team.

### Decision

The `task.assign` hook verifies that the bead's bd assignee matches the assign target, using `hexide_names.same_agent`, and refuses a mismatch with `TASK_NOT_ASSIGNEE`. A phase not running hexide-bd, an untyped request, a missing bead, a bead of another phase or a bead without a stage label is not-applicable. A failed `bd show` is refused with `CACHE_UNAVAILABLE`. The diagram below is generated from `plugins/hexide-bd/diagrams/task-assign.yaml` by `scripts/render_diagrams.py` and is the spec.

```mermaid
flowchart TD
  start["task.assign, hexide-bd hook"]
  start --> phase
  phase["phase is running hexide-bd?"]
  request["typed task request for a bead?"]
  bead["bead exists and can be read?"]
  route["belongs to this phase and has a stage?"]
  assignee["bead assignee is the assign target?"]
  accept["pass-through"]
  not_applicable["not-applicable"]
  refused_owner["refused: TASK_NOT_ASSIGNEE"]
  refused_read["refused: CACHE_UNAVAILABLE"]
  phase -->|"other profile"| not_applicable
  phase -->|"no phase file"| not_applicable
  phase -->|"yes"| request
  request -->|"no"| not_applicable
  request -->|"yes"| bead
  bead -->|"not found"| not_applicable
  bead -->|"read fails"| refused_read
  bead -->|"yes"| route
  route -->|"other phase"| not_applicable
  route -->|"no stage"| not_applicable
  route -->|"yes"| assignee
  assignee -->|"different"| refused_owner
  assignee -->|"unassigned"| refused_owner
  assignee -->|"yes"| accept
  style accept fill:#dcfae6,stroke:#067647
  style not_applicable fill:#eaecf0,stroke:#475467
  style refused_owner fill:#fde2e1,stroke:#b42318
  style refused_read fill:#fde2e1,stroke:#b42318
```

### Rationale

Checking that bd and the task agree at assignment catches a wrong recipient before work starts. Gating on the hexide-bd phase and a typed request first keeps atm-bd-lite phases and non-phase tasks, such as a "clean up x" task, unblocked.

### Consequences

**Positive:**

- An assignment to an agent other than the bead assignee is refused before the task is delivered.
- Non-phase tasks and atm-bd-lite phases pass without a check.

**Negative:**

- Until atm-bd#449 lands, a bare target is assumed to be on the hook's team, so a cross-team target named without its team can be matched against the wrong team.
- Each typed assignment in a hexide-bd phase costs one `bd show`, and a bd read failure refuses the assignment.

### Alternatives Considered

#### Alternative 1: Refuse every untyped request

**Description:**
Refuse any `task.assign` request that is not a typed bead request.

**Why Rejected:**
It would disallow any non-phase task and block the phase lead from assigning a "clean up x" task before starting the next sprint (Rand, 16 Dec).

#### Alternative 2: Warn on mismatch instead of refusing

**Description:**
Allow a mismatched assignment and print a warning.

**Why Rejected:**
The hook strategy is refuse, never warn, and Rand decided a mismatch is refused.

#### Alternative 3: Verify more and set bd properties now

**Description:**
Do further verification at assignment and set bd properties for the agent.

**Why Rejected:**
Rand placed this in the longer term, once the bd cache is working; the hook makes at most one `bd show`.
