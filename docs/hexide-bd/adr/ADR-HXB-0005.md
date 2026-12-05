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
```mermaid
flowchart TD
  start["hexide-lite phase cron tick"]
  start --> snapshot
  snapshot["read one bd-cache list"]
  close_pass["close parents with no open child, bottom-up; never close leaves"]
  ready["next bead in priority order: open, blockers closed, and no open ATM task?"]
  stage["hexide bead stage?"]
  git_gates["wave branch on origin, worktree exists, and branch merges cleanly into target?"]
  crate["crate busy or already assigned a bead in this pass?"]
  builder["build dev assignment from bead metadata and dev template"]
  assignee["bead has a named assignee selected at pour?"]
  capacity["assignee has fewer than two ASSIGNED and ACTIVE tasks including this pass?"]
  assign["Assign named assignee using references/dev-assignment.xml.j2 with bead metadata, task_id, lead, retry_limit and worktree_path"]
  builder_report["pass through builder Report without counting toward cap"]
  done["finish tick; cron stops only at atm-bd stop --phase <x>"]
  missing_assignee["Report cron:params:<id> bead has no assignee"]
  qa_report["Report QA to lead"]
  read_error["Report cache read refusal and stop run"]
  skip["skip bead"]
  snapshot -->|"cache read refused"| read_error
  snapshot -->|"read succeeds"| close_pass
  close_pass -->|"use only successful closes, including parents completed during this pass"| ready
  ready -->|"not ready, blocker close failed, or already has an open task"| skip
  ready -->|"ready"| stage
  ready -->|"no more beads"| done
  stage -->|"dev or fix"| git_gates
  stage -->|"qa"| qa_report
  stage -->|"subtask"| skip
  stage -->|"other"| skip
  git_gates -->|"any check fails"| skip
  git_gates -->|"all checks pass"| crate
  crate -->|"busy or already assigned"| skip
  crate -->|"neither"| builder
  builder -->|"builder returns nothing"| skip
  builder -->|"builder returns Report"| builder_report
  builder -->|"builder accepts bead"| assignee
  assignee -->|"no"| missing_assignee
  assignee -->|"yes"| capacity
  capacity -->|"two or more"| skip
  capacity -->|"fewer than two"| assign
  assign -->|"next bead"| ready
  builder_report -->|"next bead"| ready
  missing_assignee -->|"next bead"| ready
  qa_report -->|"next bead"| ready
  skip -->|"next bead"| ready
  style assign fill:#dcfae6,stroke:#067647
  style builder_report fill:#dcfae6,stroke:#067647
  style done fill:#dcfae6,stroke:#067647
  style missing_assignee fill:#dcfae6,stroke:#067647
  style qa_report fill:#dcfae6,stroke:#067647
  style read_error fill:#dcfae6,stroke:#067647
  style skip fill:#dcfae6,stroke:#067647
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
