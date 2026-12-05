# What is still to be written

Lite ships its profile, assignment template and legacy close scripts. Own close hook: `skills/hexide-bd/scripts/diagrams/dev-fix-close.yaml`. hxd-b5k replaces the legacy hook with the code-adjacent SSOT flow.
- hxd-b5k: the owned hook routes by stage and `metadata.phase`, verifies typed fix evidence and a local SHA, closed status and inbox counts. The old pushed-commit, subject, trailer and path checks are gone. Typed contract release/install and ATM 1.7.1 runtime checks remain outstanding.

- Hexide has no loadable `PhaseProfile` yet: `atm-bd start` cannot start it. Until it exists, register the phase hooks and own cron (hxd-jx4) by hand for the phase-file team with repository-root `--cwd`; remove them by hand at phase end. The own cron implements dev/fix dispatch and bottom-up parent closure; the lead dispatches QA/review, checks CI and lands by hand.
- LAND is not built: awaiting the authoritative stack-top source (arch-ab). QA/review dispatch is not built: awaiting the assignment template source (arch-ab). Their runtime paths hold and report to the lead.
- Wave formula `.beads/formulas/<wave>.formula.toml` unwritten: pour by hand with `branch`, `worktree` and the mandatory review bead (`hexide-sprint-plan-guidelines.md`); set `base_commit` at wave start.
- atm_bd shared git gate unreleased: lead checks branch on origin, worktree exists, clean merge before dispatch.

The phase-file template (atm-bd abd-kof), swarm profile, launch/stop, pool, pour and helpers below remain unwritten. Plan graph checks exist in atm-beads validate-plan; content checks have not run: read the checklist manually and report every failing line. Registry validation has not run. Wave 0 ran once manually; wave 1 onward has not run.

Build for named consumers; observe `atm-bd-profile.md` caps.

## To reach a first test

| # | Piece | Does | Consumer |
|---|---|---|---|
| N1 | `profile.toml`, `policy.toml` | Make Hexide loadable as an atm-bd profile | `atm-bd cron`, `console` |
| N2 | Own cron (hxd-jx4) | Assignment pass for both modes | the atm-bd cron host |
| N3 | Task-close hook | Own hook: `skills/hexide-bd/scripts/diagrams/dev-fix-close.yaml` | `atm task close` |
| N4 | Launch and stop | Through installed hmux script: start agent by name with pool harness/model, add to roster if absent, check state, stop agent and session | N2, lead |
| N5 | Harness ratio | Set Claude/Codex ratio location; reuse atm-bd's existing difficulty-to-model table (`plan_contract.py`, `DIFFICULTY_MODELS`) | N4 |
| N6 | Templates | Assignment and loader-required close messages; LAND template `references/land-assignment.xml.j2` unwritten; lead lands manually until released | N2, N3 |
| N7 | Pour | Dev beads under each wave with module label or assignee and edges, plus wave QA and report beads; architect pours ordered landing beads after the last clean wave | planner (wave 1), `hexide-bd-architect` (later waves) |

Read `atm-bd-profile.md` for N1–N6 design.

## After a first test

| # | Piece | Does | Consumer |
|---|---|---|---|
| L1 | Plan checks | Implement `hexide-bd-planning/references/plan-checks.md` checks | `hexide-bd-planning`, step 4 |
| L2 | Request helper | Create lower-module request bead, follow-up bead and edge; refuse non-lower target | `hexide-bd-dev`, step 5 |
| L3 | Final-commit check | Split dirty paths by owner; check build and clean after architect's calls | `hexide-bd-architect`, step 6 |
| L4 | Build queue | Enforce one build or test at a time per worktree | `hexide-bd-dev` |
| L5 | Architect start | Launch `hex-arch-<wave>`; on restart point it at in-progress wave | planner, lead |

## Dropped since the first draft

- No separate proof-of-completion script: dev close steps plus hook cover it.
- No module map file: identify module by label or assignee; paths and commands live in bead.
- Accepted guideline deviations: existing public names stay (A11); architect uses Basic envelope (A12); Step 1 uses PATH checks with fallback details in installation-and-troubleshooting.md (A9). Lite shares swarm's installation reference.
- Hook rebuild hxd-lyl must explicitly exclude stage:subtask; current child pour without assignee or hexide-lite label is only an interim dispatch safeguard.
- Loader-required assignment/close templates and per-team registration remain open integration checks; no generic launch/stop entry points are established.
