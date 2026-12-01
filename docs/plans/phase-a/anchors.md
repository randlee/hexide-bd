# Anchors - phase-a

Constraints captured during planning. Each anchor is a testable statement written by the orchestrator and approved by the user; the user's verbatim words are kept beneath it as provenance. Every anchor is judged at the planning gate and again at the development gate. Edit `anchors.json`, not this file; this file is rendered.

Intent: `docs/plans/phase-a/intent.md`

| ID | Status | Summary | Stated |
| --- | --- | --- | --- |
| ANC-001 | locked | H1b | 2026-11-30 |
| ANC-002 | locked | H2 | 2026-11-30 |
| ANC-003 | locked | H5 | 2026-11-30 |
| ANC-004 | locked | H7 | 2026-11-30 |
| ANC-005 | locked | H9 | 2026-11-30 |
| ANC-006 | locked | H10 | 2026-11-30 |
| ANC-007 | locked | H11 | 2026-11-30 |
| ANC-008 | locked | H12a | 2026-11-30 |
| ANC-009 | locked | H1a | 2026-11-30 |
| ANC-010 | locked | H0 | 2026-11-30 |
| ANC-011 | locked | H3 | 2026-11-30 |
| ANC-012 | locked | H4 | 2026-11-30 |
| ANC-013 | locked | H6 | 2026-11-30 |
| ANC-014 | locked | H8 | 2026-11-30 |
| ANC-015 | locked | H12b | 2026-11-30 |
| ANC-016 | locked | H13 | 2026-11-30 |
| ANC-017 | locked | H14a | 2026-11-30 |
| ANC-018 | locked | H14b | 2026-11-30 |

## ANC-001

Anchor: The close hook of a hexide-bd profile must not exceed 100 lines.

> start w/ 100 for cron, 100 for close hook.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H1b), 2026-11-30. Status: locked. Version 1.

Summary: H1b

Scope: the hexide-bd repository, the task-close hook of hexide-lite and of hexide-swarm

Deterministic check to pair with the development gate: wc -l on each hexide-bd profile's task-close hook script is <= 100

## ANC-002

Anchor: The hexide-lite profile must not spawn an agent.

> running hexide process w/ no agent spawning.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H2), 2026-11-30. Status: locked. Version 1.

Summary: H2

Scope: the hexide-bd repository, the hexide-lite skill, cron and hooks

## ANC-003

Anchor: The hexide-lite skill and the hexide-swarm skill must both be installable in one repository at the same time.

> hexide-lite can be installed side-by-side w/ hexide-swarm and user selects which to use.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H5), 2026-11-30. Status: locked. Version 1.

Summary: H5

Scope: the hexide-bd repository, the installer and the two skills

## ANC-004

Anchor: The ATM task-close hook must reject a task close when the bead of that task is not closed.

> ATM task close hook would a) verify bd closed (or reject) b) check bd ready for another task 'atm task assign <agent> bead-id'

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H7), 2026-11-30. Status: locked. Version 1.

Summary: H7

Scope: the hexide-bd repository, the task-close hook of each profile

## ANC-005

Anchor: The ATM task-close hook must deny a task close while the closing agent has an unread ATM message or a pending acknowledgement.

> We could deny close if unread messages/pending acks.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H9), 2026-11-30. Status: locked. Version 1.

Summary: H9

Scope: the hexide-bd repository, the task-close hook of each profile

## ANC-006

Anchor: Every work bead must have its assignee set when the bead is poured.

> asignee should be assigned at pour.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H10), 2026-11-30. Status: locked. Version 1.

Summary: H10

Scope: the hexide-bd repository, beads poured by the hexide-planning skill

## ANC-007

Anchor: A crate must have at most one agent working on it at a time.

> max 1-per-crate

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H11), 2026-11-30. Status: locked. Version 1.

Summary: H11

Scope: the hexide-bd repository, cron dispatch in each profile

## ANC-008

Anchor: A document that hexide-bd references from hexide must land at the same path in the destination repository.

> if hexide-bd references documents from hexide:  a) they should land in the same place on destination repo. b) hexide-bd installer or packager would pull from hexide repo.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H12a), 2026-11-30. Status: locked. Version 2.

Summary: H12a

Scope: the hexide-bd repository, the hexide-bd installer and the documents it takes from the hexide repository

## ANC-009

Anchor: The cron of a hexide-bd profile must not exceed 100 lines.

> start w/ 100 for cron, 100 for close hook.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H1a), 2026-11-30. Status: locked. Version 1.

Summary: H1a

Scope: the hexide-bd repository, the cron script of hexide-lite and of hexide-swarm

Deterministic check to pair with the development gate: wc -l on each hexide-bd profile's cron script is <= 100

## ANC-010

Anchor: Code must not be added to the hexide-bd repository before the REQ and ADR records for that code are in place in the hexide-bd repository.

> I don't want it 'moved' w/out getting records in place first.

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H0

Scope: the hexide-bd repository, every pull request that adds code to the hexide-lite or hexide-swarm skill

## ANC-011

Anchor: The hexide-lite cron must assign each ready bead that has an assignee to that assignee with `atm task assign`.

> I expect hexide-lite would include a small cron which did simple agent dispatch of any bd assigned as a team-mate automatically

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H3

Scope: the hexide-bd repository, the cron script of hexide-lite

## ANC-012

Anchor: The hexide-swarm cron must include the hexide-lite cron's dispatch of beads assigned to team-mates.

> I expect hexide-lite would include a small cron which did simple agent dispatch of any bd assigned as a team-mate automatically (I would expect the hexide-swarm cron to include this + more advanced swarm checks).

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H4

Scope: the hexide-bd repository, the cron script of hexide-swarm

## ANC-013

Anchor: A plan created by hexide-planning must work for both hexide-lite and hexide-swarm.

> hexide-planning would create a plan that would work for both.

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H6

Scope: the hexide-bd repository, the hexide-planning skill and the plans it writes

## ANC-014

Anchor: After verifying a close, the ATM task-close hook must check for a ready bead and assign it with `atm task assign <agent> <bead-id>`.

> ATM task close hook would a) verify bd closed (or reject) b) check bd ready for another task 'atm task assign <agent> bead-id'

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H8

Scope: the hexide-bd repository, the task-close hook of hexide-lite and of hexide-swarm

## ANC-015

Anchor: The hexide-bd installer or packager must pull documents referenced from hexide out of the hexide repository.

> if hexide-bd references documents from hexide:  a) they should land in the same place on destination repo. b) hexide-bd installer or packager would pull from hexide repo.

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H12b

Scope: the hexide-bd repository, the hexide-bd installer and the documents it takes from the hexide repository

## ANC-016

Anchor: A hexide-bd record must reference an atm-bd ADR, REQ or NFR by its id where it depends on one.

> ADR/REQ/NFR on atm-bd can/should be referenced by hexide-bd (atm-bd consumer)

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H13

Scope: the hexide-bd repository, every ADR, REQ and NFR record file under `docs/`

## ANC-017

Anchor: Every ADR and REQ in the hexide-bd repository must be created with the record template of the randlee/raptor repository.

> Remember all adr/req created with raptor template and pass judge-jev quality from the start.

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H14a

Scope: the hexide-bd repository, every ADR and REQ record file under `docs/`

## ANC-018

Anchor: Every ADR and REQ in the hexide-bd repository must pass the `quality` check of the judge-jev skill before the pull request that adds it is merged.

> Remember all adr/req created with raptor template and pass judge-jev quality from the start.

Said by Rand, owner-approved 2026-11-30 21:00 PT; rubric pending randlee/plan-anchor#177, 2026-11-30. Status: locked. Version 1.

Summary: H14b

Scope: the hexide-bd repository, every ADR and REQ record file under `docs/`
