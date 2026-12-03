# Choosing a parallel-work shape

Size waves by review cadence and use wave-flow rule 9 (`docs/hexide-lite/wave-flow/wave-flow.md`) for the governing graph, coordination and dispatch rules. The following is adapted to Hexide from `atm-bd-orchestration/plugins/atm-bd-orchestration/skills/atm-beads/resources/atm-beads-plan-guidelines.md`, `planning.md` (Sprint Container) and `orchestrating.md` (Passing A Bead To A Background Agent); it does not import their sprint or stack machinery.

| When | Shape |
|---|---|
| Independent work across boundaries with non-intersecting owned paths | Split along boundaries into same-wave siblings; `parallel_safe` is the default. Agents for different crates can use separate worktrees. |
| A bead consumes a named contract artifact another bead must produce | Use `must_follow` and a `blocks` edge; dependent beads can remain in the same wave. Name the artifact and why it cannot be separated. |
| A single dev bead is too large for one agent's context but needs one design owner | Use the coordinating parent, `stage:subtask` children and final merge/validate child in wave-flow rule 9; the lead does not dispatch the subtasks. |
| Independent work in different crates needs isolation | Use parallel agents in separate worktrees, then coordinate and merge into the wave's main worktree without PRs. |

Split early if work spans boundaries without a justified vertical reason, mixes closure types, risks leaving deliverables incomplete, permits an acceptance criterion to hide a slipped deliverable, or duplicates a deliverable. Split along boundaries into siblings in the same wave where feasible. A vertical slice across boundaries is appropriate only with a concrete rationale; excessive horizontal slicing that adds no useful parallelism is `OVER-SPLIT`.

`parallel_safe` requires non-intersecting `owned_paths` and independent contracts and artifacts. `must_follow` requires a named contract artifact such as a type, method, schema object or wire field; “both edit the same file” is a split defect, not a dependency rationale. Give the file one owner, move it to the appropriate contract or integration work, or combine the work. Assess the longest dependency chain (critical path), the maximum concurrently runnable work (width), and bead count; avoid a split that increases count without reducing the critical path or increasing useful width.

## Cross-crate dependency inside a wave

When a consumer crate needs a provider crate’s named contract artifact, block the consumer bead on the provider bead in the same wave; it is released as soon as that provider completes, without waiting for a new wave. For example, if `api-bead` supplies the `Store.read` contract used by `worker-bead`:

```bash
bd dep add worker-bead api-bead
```

The default edge is `blocks`: `api-bead` blocks `worker-bead`. This is a named-artifact `must_follow`, not a dependency invented because two beads edit the same file. QA and review happen once after the entire wave’s work, not for each bead.
