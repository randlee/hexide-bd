# Hexide as an atm-bd profile

Hexide runs as an atm-bd profile beside full orchestration and lite. `atm-bd queues`, `cron` and `console` must work for Hexide phases.

- Keep it understandable to the lead, architect and a person (owner, 30 Nov 2026).
- State lives only in beads; no file tracks state. Add no config files to manage; discover what software can.
- Use atm_bd’s shared Q32 assignment cron; legacy lite hook is exempt until hxd-lyl.

## Phase file

The shared phase file contains `phase`, `team` (one team), `[[hooks]]`, `[[cron]]`, optional `external_repo`, and `[plugin]` with `profile = "<package>:<Class>"` and plugin-specific keys. Hexide uses `hexide_bd:PhaseProfile` (ADR-ABD-0001). Select lite or swarm staffing; discover waves, modules and the DAG from beads.

## What is read from beads

| Question | Answer from |
|---|---|
| What is ready | `bd ready` |
| Who does a bead | assignee, set at pour |
| What order | edges |
| Is the phase over | root bead closed |

## Agent names

Name devs `<level>-<short>-<prefix>`: difficulty, module short name, project bead prefix, unique on the host. Example: `f-types-agt` is fast for `sc-agent-types` in the `agt-` project.

- Every module has one `module:<short>` label (`sc-agent-types`: `types`; Q35).
- Use atm-bd difficulties `fast`, `normal`, `hard`, abbreviated `f`, `n`, `h` in names.
- Pour sets assignee and level; the same agent takes another bead only with the same assignee.
- Names omit wave, bounding them to three per module; each agent is an ATM roster member with inbox.
- Launch maps names to windows/panes for lookup; over four agents per window is awkward.

Architect name: `hex-arch-<wave>` (owner-decided); reviewer name undecided.

## Agent pool

Sole difficulty/model source: `DIFFICULTY_MODELS` in `randlee/atm-bd-orchestration`, `plugins/atm-bd-orchestration/skills/atm-beads/scripts/plan_contract.py` (read at `994b312`). Hexide adds no table.

| Difficulty | Model classes |
|---|---|
| `hard` | fable, opus, astra |
| `normal` | terra, opus, sonnet |
| `fast` | luna, haiku |

In that file, `model_matches` matches roster `model` strings containing the class name; `difficulty_tiers` permits that difficulty and one above.

Proposals:
- Balance harnesses at launch: owner default 50/50 Claude/Codex; change for low/out-of-token accounts. Ratio location undecided; count running agents, never a file.
- Reviewer uses the opposite harness from the dev checked.

## Agent lifetime

Swarm: launch devs with ready beads; stop agents and sessions when none remain. Launch the architect per wave; stop at its final commit.

## Hooks and cron return commands

Cron and hook functions return lists of ATM commands without executing effects; ATM runs them.

## Cron

Call shared bottom-up close and atm_bd `assign_pass(cache, tasks, build_assign)` (REQ-ABD-0030). Hold each ready bead until atm_bd's shared git gate passes (branch on origin, worktree exists, clean merge into target); review and triage also require restack on the frozen target. Send holds to lead for resolution or escalation to the team oversight agent. Dispatch follows REQ-HXB-0001; dev/fix → `Assign(template=references/dev-assignment.xml.j2, vars=<bead metadata plus task_id, lead, retry_limit; worktree_path = metadata.worktree>)`, QA → `Report`, subtask → skip; `stage:land` → `Assign` to lead with `references/land-assignment.xml.j2` and vars `task_id, phase, repo, pr_number, branch, commit` only if ready and GitHub CI passes on the current head: top layer for LandStack, integration for LandPhase (REQ-ABL-0031); else skip. LandStack and LandPhase follow `wave-lifecycle.md`. After `assign_pass`, the profile launches any swarm assignee with no running agent.

## Task-close hook

hexide-bd's own dev/fix hook; SSOT `skills/hexide-bd/scripts/diagrams/dev-fix-close.yaml`. It checks closed status and unread/pending-ack inbox counts; determine applicability from registered cwd and bead stage/metadata phase. Accept triggers the cron; no parent-chain walk, next-bead assignment or agent launch/stop. Lead/cron own dispatch and lifetime. QA close passes through.

Before closing its last task, an agent files every known issue as a bead for the architect. No separate clean-up task.

## Files in the profile

| File | Purpose |
|---|---|
| `profile.toml` | names the shared cron and close hook for atm-bd cron host |
| shared Q32 cron | atm-bd assignment pass |
| close hook | shared validation above |
| `policy.toml` | loader-required; near-empty |
| templates | brief-pointer assignment message and loader-required close messages |

Implementation status/manual fallbacks: `scripts-needed.md`.
