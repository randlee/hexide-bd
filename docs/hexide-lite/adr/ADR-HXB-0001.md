# Decision: hexide wave loop and its convergence criterion

**Status:** Proposed  
**Version:** 0.3.1  
**Created:** 2026-12-02  
**Last Updated:** 2026-12-05  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-02  

---

## ADR-HXB-0001: hexide wave loop and its convergence criterion

**Status:** Proposed  

### Related Documents

- atm-bd ADR-ABD-0004: the lite finding/fix/qa bead graph that the wave loop's findings and fixes live in.
- `plugins/hexide-bd/diagrams/dev-fix-close.yaml`: the own dev/fix close hook.

### Context

Agents grow a codebase by overspecifying and writing heavy implementations. Hexide is meant as an optimisation loop that counters this growth: swarm tasks on a minimal dependency graph, on one branch, run by parallel agents, with a control loop that removes bloat. A loop needs a rule for what happens to each wave's findings and a criterion for when it has converged.

**Problem Statement:**

Decide how findings flow from one wave to the next, which wave ends the loop, and how to tell that the loop is converging.

Forces:

- Parallel agents on one branch produce controlled chaos; without a control loop, bloat and churn accumulate.
- QA turns up churn (findings that are not real bugs) as well as real bugs; counting all findings alike would reward churn.
- On a tight codebase only adversarial findings remain, so the number of rounds needed differs from codebase to codebase.
- Every finding must be accounted for at phase end, so each fix must be traceable to its finding and back.

### Decision

Each wave executes and then freezes; its findings are fixed in the next wave.

**Key Principles:**

- A wave executes, then freezes: no further commits go to it. Hexide runs full QA once per wave; quality-mgr and the Hexide reviewer review the frozen head. Before closing its QA task, quality-mgr files every finding as a bead and reports each finding's code (for example RBP-003), bead id and blocking yes/no. QA declines ceremony findings; hexide-arch triages the findings.
- Triage pours every accepted wave n finding's fix into wave n+1 beside its sprints, not before the whole wave: a dev fix bead and a QA bead assigned only to the QA agent(s) that reported the finding. There is no sanity bead (Rand 18:42, 3 Dec).
- Triage gives a blocking fix a blocks dependency to each sprint it blocks: the sprint depends on the fix. A non-blocking fix has no blocking edge; it has only a related link to its finding. Unaffected wave n+1 sprints remain parallel to the fixes.
- At wave N freeze, cut and dispatch wave N+1 from the frozen head without waiting for wave-N review closure or CI; red wave-N CI becomes a wave-N+1 bead.
- The next wave is poured while the current one runs, and new work drops into it.
- The lead, with hexide-arch, labels the last planned wave FINAL; there is no fixed round count. Each wave merges forward to the next wave at wave end. The final wave has no next wave: before land it verifies the stack is mergeable after all fixes are QA approved and CI is green (Rand 7 Dec: "Merge forward to next wave at wave end.  Final wave has no next wave , final wave verifies stack mergeable after all fixes qa approved and ci green before land.").
- Each fix references its finding and each finding its fix, through a bd `related` dependency between the fix bead and the finding bead (`bd dep add <fix> <finding> -t related`). It does not block: only `blocks` edges gate `bd ready`.
- At phase end, the quality-mgr findings audit accounts for every finding and confirms it done (standard quality-mgr).
- Convergence criterion: real-bug findings per wave fall wave over wave; churn findings are declined at triage; code size falls toward a baseline that cannot easily be optimised further. No numeric threshold is set.

### Rationale

Rand Lee states that what matters is finding quality: real bugs should drop over time, and churn that QA turns up must be squashed by Hexide review and hexide-arch triage. With Hexide review, quality-mgr and hexide-arch triage, findings should drop quickly, so the lead can judge when a wave should be FINAL from the trend rather than from a count fixed in advance. Rand Lee (22:14, 3 Dec) set the freeze and the wave n+1 placement of all fixes, superseding the 18:42 current-wave fixes and restoring the 22:33 (2 Dec) rule.

### Consequences

**Positive:**

- Real-bug findings, not the raw finding count, measure progress, so churn does not count as work.
- Code size falls toward a baseline, countering agent-made growth.
- Every finding is traced to its fix in both directions and accounted for at phase end.
- The `related` dependency links fix and finding without blocking either bead.

**Negative:**

- The end of the loop depends on the lead's judgement with hexide-arch; no rule ends it automatically.
- Without numeric thresholds, convergence is a trend that arch-ai must verify by a data pull from sc-agent and sc-runtime, not a pass/fail check.
- Each wave carries the cost of two reviews and a triage step.
- A frozen wave cannot be patched, so even a blocking finding waits one wave.

### Alternatives Considered

#### Alternative 1: Fixed round count

**Description:**

End the loop after a set number of waves.

**Pros:**

- Predictable schedule.

**Cons:**

- The rounds needed differ by codebase; on a tight codebase only adversarial findings remain.

**Why Rejected:**

Rand Lee rejected it (19:02, Q8): when a wave is FINAL is decided with the lead, with no fixed round count.

#### Alternative 2: Converge on total finding count

**Description:**

Treat the loop as converged when the number of all findings per wave falls.

**Pros:**

- Simple to count.

**Cons:**

- Churn findings count as progress or regress alike with real bugs.

**Why Rejected:**

Rand Lee (19:31): what matters is finding quality; churn must be squashed at triage, so only real-bug findings measure convergence.

### Implementation

Source quotes (Rand Lee, relayed by arch-ai, 2 Dec 2026):

- 13:44 (4 Dec, on arch-ab decision 7, "FINAL means (a): findings on the last wave open a fix-only wave"): "7. You are defining final wave as FIX ONLY? I think that is a good strategy."
- 22:33 (Q25, arch-ai message 01M8X9QSTBT619VAH9GZRFQ8AA): "for a non-FINAL wave, your inference is right (reviews start when the wave's dev beads are done; next wave poured while the current runs). Add: new beads drop into the new wave, and fixes for wave n-1 findings are poured as tasks in wave n, each with a back link to its finding."
- 17:43 (FINAL in-wave fixes superseded by 22:14, 3 Dec): "hexide: a wave can be labelled the FINAL wave. In it, all findings are fixed and QA'd by the QA subagent that reported them (standard QA). Otherwise findings become dev tasks, with dependencies, in the next wave. Each fix references its finding, both ways. At phase end, the review accounts for every finding and confirms it done in a post-mortem (standard quality-mgr). Hexide is an optimisation loop with swarm tasks: minimal dependency graph, same branch, parallel agents, controlled chaos with a control loop that removes bloat."
- 19:02 (Q8, arch-ai message 01M8WXX667Y973D4YMCSBWS8T5): "when a wave is FINAL is decided with the lead. With hexide review + quality-mgr + hexide-arch triage, findings should drop quickly. On a tight codebase only adversarial findings remain, and hexide-arch is trained to counter those. Expectation: hexide on existing code (e.g. sc-runtime) shrinks the codebase until it reaches a baseline that can't easily be optimized further. This counters the growth agents manufacture by overspecifying and heavy implementations. arch-ai verifies with a data pull from sc-agent and sc-runtime."
- 19:31 (arch-ai message 01M8X1VBHWM8VBHE3M5V8K2P2A, quoted; recorded in rulings-1120.md 19:31 in other words): "what matters is finding quality: real bugs should drop over time, and churn QA turns up must be squashed by hexide review/hexide-arch triage."

Amendment (5 Dec 2026, arch-ab 09:55; Rand 09:40, hxd-ajm.25): QA drops ceremony findings before pouring; every non-ceremony finding becomes a bead. The cron dispatches ready, gate-passing beads without a wave filter.

Amendment (Rand 5 Dec 2026, direct to hex-lead; recorded on hxd-ajm.62, implemented by hxd-ajm.64): full QA runs once per wave. Before QA closes, quality-mgr files each finding with code, bead id and blocking yes/no. Triage pours wave n fixes beside wave n+1 sprints, adds a blocks edge only to the sprint(s) a blocking fix blocks, and gives a non-blocking fix only a related finding link.