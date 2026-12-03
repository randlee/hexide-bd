| When | Shape / check |
|---|---|
| Split early | Split across boundaries into same-wave siblings when work crosses an unjustified boundary, mixes closure types, risks incomplete deliverables, hides a slipped acceptance criterion, or duplicates work. |
| Vertical vs horizontal | Justify a cross-boundary vertical slice; horizontal slicing that adds no usable parallelism is `OVER-SPLIT`. |
| Independent work | `parallel_safe` is default: require non-intersecting `owned_paths`, contracts and artifacts. Different crates may use separate worktrees; see wave-flow rule 9. |
| Required contract | `must_follow` requires a named type, method, schema object or wire field. “Both edit one file” is a split defect: give it one owner, move it to contract/integration work, or merge the beads. Example: `bd dep add worker-bead api-bead` adds a blocks edge; the worker using `Store.read` is released when `api-bead` completes, in the same wave. |
| One dev needs help | Use the coordinating parent and `stage:subtask` children in wave-flow rule 9. |
| Evaluate the cut | Compare critical path (longest dependency chain), width (maximum runnable work) and bead count; do not add beads without shortening the path or increasing useful width. |
| Sources | Adapted (Rand 15:09) from `atm-bd-orchestration/plugins/atm-bd-orchestration/skills/atm-beads/resources/atm-beads-plan-guidelines.md`, `planning.md` and `orchestrating.md`; no sanity stage, no sprint stacks. |
