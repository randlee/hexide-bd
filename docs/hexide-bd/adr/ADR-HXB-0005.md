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
  start["phase cron tick (every 30 s), hexide-bd cron"]
  start --> identity
  identity["authenticated caller identity present?"]
  hook["cron hook?"]
  journal["drain journal, collect escalations, then sync phase cache"]
  stop_check["sync and read phase root; any pending writes?"]
  wave_freeze["wave frozen; lead pours hexide-wave-end (not done by cron)"]
  wave_pour["formula creates hexide-wave-review and quality-wave-review in parallel; triage needs both"]
  prepare["prepare selected assignment: check stage, readiness and assignee transition; record phase_bead when absent (including review)"]
  retry["unconfirmed assignments? select fresh or rotating retry, then at most 32 assignments per tick (atm action limit)"]
  emit["pack cron output within ATM limits; report escalations then mark announced"]
  phase["phase root open?"]
  close_pass["bottom-up close of parents whose children are all closed and with no open blockers (never leaves)"]
  ready["bead open with all blockers closed (triage needs both review and QA closed)?"]
  stage["ready bead stage?"]
  duplicate["bead already has an open ATM task?"]
  quality_install["wave_end_role quality-wave-review has orchestration quality-mgr installed?"]
  metadata["dispatch metadata complete?"]
  qa_role["QA has a qa-role member; wave QA pour-named assignee has role qa?"]
  assignee["pour-named assignee available (lead for LAND)?"]
  load["recipient has room (pour-named assignee; lead for LAND)?"]
  template["build template vars from inherited metadata; default mode normal and reduce from phase"]
  qa_inputs["wave, mode, frozen_commit and report_bead present?"]
  qa_roster["wave 1 or aggressive uses full repo roster; later normal/conservative uses related finding reviewers"]
  assign["assign<br/>atm task assign #lt;assignee#gt; --task-id #lt;bead#gt;"]
  deferred["pass-through: cache sync deferred; next tick retries"]
  emitted["handled if assignments, otherwise pass-through: packed cron-output and selected assignments; record attempt and retry state"]
  error["pass-through: cron-output error"]
  hold["hold: report to lead"]
  refused_identity["pass-through: REQUEST_INVALID: caller.identity is required (stderr)"]
  skip["skip"]
  stop_false["stop: false"]
  stop_true["stop: true"]
  identity -->|"no on cron.tick"| refused_identity
  identity -->|"no on cron.stop"| stop_false
  identity -->|"yes"| hook
  hook -->|"cron.tick"| journal
  hook -->|"cron.stop"| stop_check
  journal -->|"drain or sync fails"| error
  journal -->|"sync deferred; retry next tick"| deferred
  journal -->|"drained and synced"| phase
  stop_check -->|"pending #gt; 0"| stop_false
  stop_check -->|"no pending and root closed"| stop_true
  stop_check -->|"no pending and root open, or read fails"| stop_false
  wave_freeze -->|"pour wave, mode, reduce, base_commit, frozen_commit, report_bead, reviewer, qa-role quality and architect"| wave_pour
  wave_pour -->|"next cron reads the poured beads; triage stays blocked until both review and QA close"| identity
  prepare -->|"prepared"| retry
  prepare -->|"preparation refuses; warn and dispatch"| retry
  retry -->|"fresh assignments proceed"| emit
  retry -->|"attempt not confirmed; report and hold for this tick"| emit
  retry -->|"retry one held assignment in bead-id rotation"| emit
  emit -->|"packed successfully; acknowledge escalations"| emitted
  emit -->|"packing exceeds limits; leave escalations unannounced"| error
  phase -->|"root missing, or cache/ATM read fails"| error
  phase -->|"closed on cron.tick; emit escalations only, no assignments"| emit
  phase -->|"open"| close_pass
  close_pass -->|"a parent write fails; report error, do not release its dependants, continue pass"| ready
  close_pass -->|"done"| ready
  ready -->|"no"| skip
  ready -->|"yes"| duplicate
  stage -->|"subtask"| skip
  stage -->|"any other stage"| skip
  stage -->|"land"| quality_install
  stage -->|"qa or review"| quality_install
  stage -->|"dev or fix"| quality_install
  duplicate -->|"yes"| skip
  duplicate -->|"no"| stage
  quality_install -->|"wave QA and missing; warn"| metadata
  quality_install -->|"installed, or not wave QA"| metadata
  metadata -->|"missing"| hold
  metadata -->|"complete"| qa_role
  qa_role -->|"QA and no qa-role member; warn"| assignee
  qa_role -->|"wave QA assignee is not qa; warn"| assignee
  qa_role -->|"yes, or non-QA"| assignee
  assignee -->|"no; warn"| load
  assignee -->|"yes"| load
  load -->|"2 or more open tasks"| skip
  load -->|"qa role"| template
  load -->|"fewer than 2"| template
  template -->|"template unavailable"| hold
  template -->|"wave_end_role triage: architect-triage-assignment.xml.j2 (hexide-wave-triage)"| assign
  template -->|"wave_end_role quality-wave-review: quality-wave-review-assignment.xml.j2"| qa_inputs
  template -->|"stage review: review-assignment.xml.j2 (hexide-wave-review)"| assign
  template -->|"dev/fix use dev; plain QA uses qa; LAND uses land template"| assign
  qa_inputs -->|"missing"| hold
  qa_inputs -->|"yes"| qa_roster
  qa_roster -->|"invalid inputs/config or unresolved related finding reviewer; warn"| assign
  qa_roster -->|"reviewers selected and frozen/worktree/report inputs passed"| assign
  assign -->|"after the pass"| prepare
  hold -->|"after the pass"| prepare
  skip -->|"after the pass"| prepare
  style assign fill:#dcfae6,stroke:#067647
  style deferred fill:#dcfae6,stroke:#067647
  style emitted fill:#dcfae6,stroke:#067647
  style error fill:#dcfae6,stroke:#067647
  style hold fill:#dcfae6,stroke:#067647
  style refused_identity fill:#dcfae6,stroke:#067647
  style skip fill:#dcfae6,stroke:#067647
  style stop_false fill:#dcfae6,stroke:#067647
  style stop_true fill:#dcfae6,stroke:#067647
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
