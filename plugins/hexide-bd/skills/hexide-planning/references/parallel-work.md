| When | Shape / check |
|---|---|
| Split early | Split across boundaries into same-wave siblings when work crosses an unjustified boundary, mixes closure types, risks incomplete deliverables, hides a slipped acceptance criterion, or duplicates work. |
| Vertical vs horizontal | Justify a cross-boundary vertical slice; horizontal slicing that adds no usable parallelism is `OVER-SPLIT`. |
| Independent work | `parallel_safe` is default: require non-intersecting `owned_paths`, contracts and artifacts. Different crates may use separate worktrees; see wave-flow rule 9. |
| Required contract | `must_follow` requires a named type, method, schema object or wire field. “Both edit one file” is a split defect: give it one owner, move it to contract/integration work, or merge the beads. Example: `bd dep add worker-bead api-bead` adds a blocks edge; the worker using `Store.read` is released when `api-bead` completes, in the same wave. |
| One dev needs help | Use the coordinating parent and `stage:subtask` children in wave-flow rule 9. |
| Evaluate the cut | Compare critical path (longest dependency chain), width (maximum runnable work) and bead count; do not add beads without shortening the path or increasing useful width. |
| Sources | Adapted (Rand 15:09) from `atm-bd-orchestration/plugins/atm-bd-orchestration/skills/atm-beads/resources/atm-beads-plan-guidelines.md`, `planning.md` and `orchestrating.md`; no sanity stage, no sprint stacks. |

# Shared wave and parallel-work rules

1. Beads are poured continuously while work runs (16:58).
2. Lite and swarm use one orchestration pattern with two staffing modes: lite picks among the team’s current devs by level (set at pour; 16:58, 2 Dec); swarm uses a fresh dedicated dev agent per crate, with level and model set at pour (Rand 15:11, 3 Dec 2026; arch-ai 01M8Z2V81KATBP57BZZAWQ3QF5).
3. QA/review runs once after all work in the wave, never per bead: every wave gets a Hexide review and a quality-mgr review. Reviewers pour their findings as beads in wave n (Rand 15:11, 3 Dec 2026; 16:58, 2 Dec).
4. **Normal wave:** the architect turns wave n's findings into dev tasks in the NEXT wave, with proper dependencies. Work already in that wave may have landed (17:43 b).
5. **FINAL wave:** a wave can be labelled FINAL. Every finding in it is fixed, then QA'd by the QA subagent that reported it (standard QA) (17:43 a).
6. Each fix references its finding and the finding references the fix, both ways (17:43 c).
7. **Phase end:** the review accounts for every finding and confirms it done, in a post-mortem (standard quality-mgr) (17:43 d).
8. Final-wave findings must be small, focused and verifiable per bead, or the phase never converges (16:58).
9. **Work inside a wave** (Rand 15:03, 15:06 and 15:07, 3 Dec 2026; review-cadence sizing relayed by arch-ai, message 01M8Z2HZ5TARY8ADBWED0CP05V):
   - A wave is a review cycle, not a dependency step. Size it by review cadence; put parallelism in worktrees and subagents, not extra waves. It can hold many beads, including a dependent chain in one crate. Order that chain with `bd dep add <later> <earlier>`; one dev works it in order.
   - A profile must not assign a bead in a crate while another bead in that crate is in progress (REQ-HXB-0001). Parallel agents with separate worktrees work on different crates, coordinate, and merge into the wave's main worktree without PRs.
   - For parallel work within one crate, use one frontier-class coordinating dev bead and `stage:subtask` children `<parent>.sub-<n>`, one per background subagent. Each child is in the coordinator's crate, has no assignee and no `hexide-lite` label, and is never dispatched by the lead, hook or cron. The coordinator runs the children, coordinates and merges their work, applies their results and closes every child before its own bead. The parent brief has `## Coordination` naming these responsibilities.
   - Add a final child, “merge + validate into the wave worktree”, owned by the coordinator in the parent brief, also `stage:subtask` with no assignee or `hexide-lite` label, and blocked by every other child. The coordinator merges, validates and pushes the wave branch before closing this child, so the bottom-up cron cannot close the parent before the result is pushed.
   - The coordinator sends each subagent the child bead from `bd show <child> --json` in its prompt. Subagents do not write to beads or ATM; the coordinator applies their results. They merge locally into the wave worktree without PRs; the coordinator pushes the wave branch after the merge, so the parent commit is on `origin/<wave-branch>` when the close script checks it.

Implementation status: `../../hexide-swarm/references/scripts-needed.md`.
