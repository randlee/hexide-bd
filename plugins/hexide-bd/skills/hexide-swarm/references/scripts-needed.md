# What is still to be written

Single implementation-status list. Lite ships its profile, assignment template and legacy close scripts. All hook behavior statements in these skills describe the ADR-ABD-0003 target, not the shipped legacy hook. The locked shared-hook design (ADR-ABD-0003: closed bead + inbox, no parent walk or next assignment) differs from the legacy hook; hxd-lyl tracks that rebuild. Until a listed piece exists, do its step by hand, disclose that fallback and ship no placeholder.

The shared phase-file template (atm-bd abd-kof), swarm profile/cron, launch/stop, pool, pour and helpers below remain unwritten. Plan graph checks exist in atm-beads validate-plan; the content checks have not been run: read the checklist manually and report each failing line. Registry validation is not run. Wave 0 ran once by hand; wave 1 onward has not run.

Each row names its consumer; a piece with no consumer is not built. Caps are specified in `atm-bd-profile.md`.

## To reach a first test

| # | Piece | Does | Consumer |
|---|---|---|---|
| N1 | `profile.toml`, `policy.toml` | Make Hexide loadable as an atm-bd profile | `atm-bd cron`, `console` |
| N2 | Cron script | Ready bead: skip if module busy, launch the assignee if not running, assign | the atm-bd cron host |
| N3 | Task-close hook | Shared dev/fix design: verify closed bead and clear inbox; no parent walk, next assignment or agent lifecycle | `atm task close` |
| N4 | Launch and stop | Start an agent by name on a harness and model from the pool, add it to the roster if missing, check its state, stop it and its session, through the installed hmux script | N2, lead |
| N5 | Harness ratio | Where the Claude/Codex ratio is set. The difficulty-to-model table already exists in atm-bd (`plan_contract.py`, `DIFFICULTY_MODELS`) | N4 |
| N6 | Templates | The assignment message and the close messages the loader requires | N2, N3 |
| N7 | Pour | Dev beads under each module's feature with assignee, edges, the wave's QA and report beads | the planner (wave 1), `hexide-architect` (later waves) |

See `atm-bd-profile.md` for the design of N1 to N6.

## After a first test

| # | Piece | Does | Consumer |
|---|---|---|---|
| L1 | Plan checks | The checks of `hexide-planning/references/plan-checks.md` | `hexide-planning`, step 4 |
| L2 | Request helper | Request bead in the lower module, follow-up bead and edge; refuses a non-lower target | `hexide-dev`, step 5 |
| L3 | Final-commit check | Dirty paths split by owner; build and clean check after the architect's calls | `hexide-architect`, step 6 |
| L4 | Build queue | One build or test at a time per worktree | `hexide-dev` |
| L5 | Architect start | Launch `hex-arch-<wave>`; on restart point it at the wave in progress | the planner, the lead |

## Dropped since the first draft

- A separate proof-of-completion script: the dev's own close steps plus the close hook cover it.
- A module map file: the module is the bead's feature; its paths and commands are in the bead.

- Accepted guideline deviations: existing public names stay (A11); architect uses the Basic envelope (A12); Step 1 uses PATH checks with fallback details in installation-and-troubleshooting.md (A9). Lite shares swarm's installation reference.
- Hook rebuild hxd-lyl must explicitly exclude stage:subtask; current child pour (no assignee or hexide-lite label) is only an interim dispatch safeguard.
- Swarm cron is unwritten; launch/stop uses the installed hmux script and must stop the session too.
- Loader-required assignment/close templates and per-team registration remain open integration checks; no generic launch/stop entry points have been established.
