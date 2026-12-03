# hexide-lite wave flow

Status: design draft for Rand. No code. Sources: Rand 16:58 and 17:43 PT, 2 Dec 2026, relayed by arch-ai (01M8WPJTQ0QJ6NDNG67HKCANYJ, 01M8WS6NNTHM7V7C7RKDG0EZZH). It reuses the lite graph (atm-bd ADR-ABD-0004, PR #43) where it fits: finding beads with fix/qa rounds, and cron bottom-up close.

## 1. What hexide is

Hexide is an optimisation loop run by a swarm, not scheduled sprints (Rand: "controlled chaos with a control loop that removes bloat"):
- Order comes from a minimal dependency graph, not a sprint sequence.
- Everything lands on one branch.
- Agents run in parallel.

## 2. Rand's rules

1. Beads are poured continuously while work runs (16:58).
2. lite picks the dev agent by level (fast, normal, hard). Swarm picks by crate, with level and model set at pour; it is otherwise the same flow (16:58).
3. Every wave gets a Hexide review and a quality-mgr review. Reviewers pour their findings as beads in wave n (16:58).
4. **Normal wave:** the architect turns wave n's findings into dev tasks in the NEXT wave, with proper dependencies. Work already in that wave may have landed (17:43 b).
5. **FINAL wave:** a wave can be labelled FINAL. Every finding in it is fixed, then QA'd by the QA subagent that reported it (standard QA) (17:43 a).
6. Each fix references its finding and the finding references the fix, both ways (17:43 c).
7. **Phase end:** the review accounts for every finding and confirms it done, in a post-mortem (standard quality-mgr) (17:43 d).
8. Final-wave findings must be small, focused and verifiable per bead, or the phase never converges (16:58).

## 3. Wave flow

```mermaid
flowchart TD
  pour["Pour dev beads into wave n<br/>(minimal dependency graph; level set at pour)"] --> dev["Cron assigns ready dev beads<br/>agents in parallel, one branch"]
  dev --> close["Dev commits, closes bead, closes task<br/>(dev/fix close hook, ADR-ABD-0003)"]
  close --> devdone{"All wave n dev beads closed?"}
  devdone -->|"no"| dev
  devdone -->|"yes"| reviews["Hexide review + quality-mgr review"]
  reviews --> findings["Reviewers pour finding beads in wave n"]
  findings --> final{"Wave n labelled FINAL?"}
  final -->|"no"| triage["Architect: each finding becomes a dev task<br/>in wave n+1, with dependencies<br/>fix references finding, finding references fix"]
  triage --> pour
  final -->|"yes"| fixfinal["Each finding fixed in wave n"]
  fixfinal --> qafinal["QA'd by the QA subagent that reported it"]
  qafinal -->|"fails"| fixfinal
  qafinal -->|"passes"| postmortem["Phase-end review (quality-mgr post-mortem):<br/>every finding accounted for and confirmed done"]
  postmortem --> phaseclose["Cron closes bottom-up:<br/>fix / qa, finding, wave, phase"]
```

## 4. Bead graph

Solid arrows are parent-child; dotted arrows are blocks or references.

```mermaid
flowchart BT
  phase["phase bead"]
  wn["wave n bead"]
  wn1["wave n+1 bead"]
  wf["wave FINAL bead"]
  dn["dev beads (wave n)"]
  rev["Hexide + quality-mgr review (wave n)"]
  fnd["finding bead (wave n)"]
  dfix["dev task fixing the finding (wave n+1)"]
  ffin["finding bead (FINAL wave)"]
  ffix["fix (FINAL wave)"]
  fqa["QA by the reporting QA subagent"]
  pm["phase-end post-mortem (quality-mgr)"]
  wn -->|"child of"| phase
  wn1 -->|"child of"| phase
  wf -->|"child of"| phase
  dn -->|"child of"| wn
  rev -->|"child of"| wn
  fnd -->|"child of"| wn
  dfix -->|"child of"| wn1
  ffin -->|"child of"| wf
  ffix -->|"child of"| ffin
  fqa -->|"child of"| ffin
  pm -->|"child of"| phase
  dn -.->|"blocks"| rev
  fnd -.->|"fixed by"| dfix
  dfix -.->|"fixes"| fnd
  ffix -.->|"blocks"| fqa
  fqa -.->|"blocks"| pm
  fnd -.->|"blocks"| pm
```

Notes:
- **Where a finding lives:** a finding is a child of the wave that found it. In a normal wave its fix is a dev task in wave n+1 and the two reference each other (rule 6). A wave-n+1 dev task depends only on what it needs, not on the whole of wave n (minimal dependency graph).
- **What closes a normal-wave finding:** the dev task that fixes it. The next wave's reviews see the result.
- **Agent choice:** a `level:` label set at pour on lite (fast, normal, hard). Swarm sets `crate:` plus level and model.
- **Close:** cron closes bottom-up as in lite. The phase closes only after the post-mortem, which every finding blocks.

## 5. Open questions

1. **Who labels a wave FINAL, and when:** the lead, the architect, or Rand?
2. **A FINAL-wave fix that fails QA:** the flow loops fix and QA inside the FINAL wave (lite's rounds). Should there be a cap before it goes to the lead?
3. **Bead mechanics for "references both ways":** use a `bd` relation (for example `discovered-from` plus a note) or a field in the bead's metadata?
