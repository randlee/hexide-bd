# Decision: Hexide triage of changes that touch a hot path

**Status:** Proposed  
**Version:** 0.1.0  
**Created:** 2026-12-03  
**Last Updated:** 2026-12-03  
**Owner:** Rand Lee  
**Decision Date:** 2026-12-03  

---

## ADR-HXB-0002: Hexide triage of changes that touch a hot path

**Status:** Proposed  

### Related Documents

- ADR-HXB-0001: the wave loop whose hexide-arch triage and QA steps apply this rule.
- `plugins/hexide-bd/agents/hexide-bd-architect.md` step 4: the triage guidance that carries this rule.

### Context

A hot path is code that a record pins to a benchmark: an NFR with a benchmark gate, sitr pointers from that NFR to the hot functions, and a `HOT PATH` marker at each pinned item. Hot paths carry hours of optimisation, and a change that touches one can undo it: in atm-core, edits near the message writer dropped throughput from 45k to 2k msg/s, and re-fixing that is churn on an already optimised path. Hexide needs a rule, in every repo it runs on, for how hexide-arch triage and QA treat such a change.

**Problem Statement:**

Decide what happens to a change that touches a pinned hot path, given that each regression costs about 10x the change to re-verify.

Forces:

- Re-verifying a hot path with a benchmark run costs about 10x the change itself.
- A change aimed at improving the benchmark is low risk to attempt, because the benchmark run is part of that work.
- Any other change touching a hot path carries a high regression risk.
- Agents still need to change code near hot paths, so a hard block would stall legitimate work.

### Decision

A touch on a pinned hot path raises a warning, not a merge block. hexide-arch at triage, and QA, decide what happens to the change.

**Key Principles:**

- A change aimed at improving the hot path's benchmark may proceed; it includes a benchmark run.
- Any other change that touches a hot path is rejected at hexide-arch triage and at QA unless its benefit is worth about 10x its cost (a 10% risk/reward ratio).
- The default is to leave the hot path alone or route the change around it.
- The rule applies in every repo hexide runs on, not only sc-runtime.

### Rationale

Rand Lee ruled that a touch on a hot path warns rather than blocks (Q18), and that, since re-verification costs about 10x the change, only benchmark-improving changes or changes worth that cost go ahead (Q27). The rule's scope, every repo hexide runs on rather than only sc-runtime, is arch-ai's request (message 01M8XEMTB64ZFF3QQWB7BC7C3M), not a Rand Lee ruling; plan section 5 pilots it on sc-runtime first. Source: plan section 5, `sc-runtime-hexide-case-study-plan.md` (Rand Lee Q18 23:36, Q27 23:57 with the verbatim 10% risk/reward wording, and Q27 settled 23:59, 2 Dec 2026, relayed by arch-ai message 01M8XEMTB64ZFF3QQWB7BC7C3M).

### Consequences

**Positive:**

- Optimised paths are protected from regression churn such as the atm-core 45k to 2k msg/s drop.
- Benchmark-improving work stays cheap to attempt.
- No merge is blocked by tooling; the decision stays with hexide-arch and QA.

**Negative:**

- A warning can be ignored; protection depends on hexide-arch and QA applying the rule.
- Rejected changes must route around the hot path, which can add code elsewhere.
- Judging whether a benefit is worth about 10x its cost is a judgement call, not a pass/fail check.
- Each hot path needs an NFR, sitr pointers and markers kept in sync.

### Alternatives Considered

#### Alternative 1: Merge block

**Description:**

Block any merge whose change touches a pinned hot path.

**Pros:**

- Strongest protection of hot paths.

**Cons:**

- Stalls legitimate work, including benchmark-improving changes.

**Why Rejected:**

Rand Lee rejected it (Q18): a touch raises a warning, not a merge block.

#### Alternative 2: No rule

**Description:**

Treat changes to hot paths like any other change.

**Pros:**

- No triage overhead.

**Cons:**

- Regression churn on optimised paths, as in atm-core's writer.

**Why Rejected:**

Each regression costs a benchmark re-verification of about 10x the change, and re-fixing it is churn on a path already optimised.