# hexide-lite wave flow

Status: design draft for Rand. No code. Sources: Rand 16:58, 17:43, 19:02 and 19:31 PT, 2 Dec 2026, relayed by arch-ai (01M8WPJTQ0QJ6NDNG67HKCANYJ, 01M8WS6NNTHM7V7C7RKDG0EZZH, 01M8WXX667Y973D4YMCSBWS8T5, 01M8X1VBHWM8VBHE3M5V8K2P2A). It reuses the lite graph (atm-bd ADR-ABD-0004, PR #43) where it fits: finding beads with fix/qa rounds, and cron bottom-up close.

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
9. A wave is a review cycle, not a dependency step; size waves by review cadence. A wave can hold many beads, including several dependent beads for one crate. Add `blocks` edges within the wave (`bd dep add <later> <earlier>`); one dev works that dependent chain in order, one bead at a time. For parallel work, create one coordinating parent bead with one child bead per parallel agent or subagent. The parent brief makes its assignee responsible for coordinating the children and merging their worktrees into the wave’s main worktree; each child describes one agent’s piece. Independent beads can run in parallel: several agents may use their own worktrees, coordinate, and merge those worktrees back into the wave's main worktree without PRs; one dev may also run several beads in parallel through subagents and is responsible for coordinating and merging their work. Put parallelism in worktrees and subagents, not extra waves (Rand 15:03, 15:06 and 15:08, 3 Dec 2026, via arch-ai 01M8Z2CGBGBV8E5FDS9R9SSJ7C and 01M8Z2HZ5TARY8ADBWED0CP05V).

## 3. Wave flow

In a non-FINAL wave, reviews start when the wave's dev beads are done, and the next wave is poured while the current one runs. New beads drop into the new wave. Fixes for wave n-1's findings are poured as tasks in wave n, each with a back link to its finding (Rand, Q25, 22:33).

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

## 5. Convergence (Rand 19:02, Q8, and 19:31)

- **FINAL is decided with the lead**, with hexide-arch. There is no fixed round count.
- **Expected shape:** with a Hexide review, a quality-mgr review and hexide-arch triage every wave, findings drop quickly wave over wave. On a tight codebase only adversarial findings remain, and hexide-arch is trained to counter them.
- **Goal on existing code:** hexide shrinks the codebase to a baseline that can't easily be optimised further. This counters the growth agents manufacture by overspecifying and by heavy implementations.
- **Finding quality is the measure:** real bugs must drop over time. Churn that QA turns up is squashed at Hexide review and hexide-arch triage (declined with a reason), not turned into dev tasks.
- **Check:** arch-ai verifies the trend with a data pull from sc-agent and sc-runtime. The per-wave counts it needs (real-bug findings, declined churn, code size) come from the finding beads and the triage.

## 6. Resolved questions

1. **Who labels FINAL:** the lead, with hexide-arch (Q8).
2. **Cap on FINAL fix/QA rounds:** not ruled. Inferred from Q8 (the lead decides FINAL): no fixed cap.
3. **Two-way references:** a bd `related` dependency between the fix bead and its finding (`bd dep add <fix> <finding> -t related`). It doesn't block: only `blocks` edges gate `bd ready` (`bd dep add --help`). That `bd show` lists it on both beads is to be checked at first use.

Record: ADR-HXB-0001.
