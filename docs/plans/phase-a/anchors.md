# Anchors - phase-a

Constraints captured during planning. Each anchor is a testable statement written by the orchestrator and approved by the user; the user's verbatim words are kept beneath it as provenance. Every anchor is judged at the planning gate and again at the development gate. Edit `anchors.json`, not this file; this file is rendered.

Intent: `docs/plans/phase-a/intent.md`

| ID | Status | Summary | Stated |
| --- | --- | --- | --- |
| ANC-001 | proposed | H1b | 2026-11-30 |
| ANC-002 | proposed | H2 | 2026-11-30 |
| ANC-003 | proposed | H5 | 2026-11-30 |
| ANC-004 | proposed | H7 | 2026-11-30 |
| ANC-005 | proposed | H9 | 2026-11-30 |
| ANC-006 | proposed | H10 | 2026-11-30 |
| ANC-007 | proposed | H11 | 2026-11-30 |
| ANC-008 | proposed | H12a | 2026-11-30 |
| ANC-009 | proposed | H1a | 2026-11-30 |

## ANC-001

Anchor: The close hook of a hexide-bd profile must not exceed 100 lines.

> start w/ 100 for cron, 100 for close hook.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H1b), 2026-11-30. Status: proposed. Version 1.

Summary: H1b

Scope: the hexide-bd repository, the task-close hook of hexide-lite and of hexide-swarm

Deterministic check to pair with the development gate: wc -l on each hexide-bd profile's task-close hook script is <= 100

## ANC-002

Anchor: The hexide-lite profile must not spawn an agent.

> running hexide process w/ no agent spawning.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H2), 2026-11-30. Status: proposed. Version 1.

Summary: H2

Scope: the hexide-bd repository, the hexide-lite skill, cron and hooks

## ANC-003

Anchor: The hexide-lite skill and the hexide-swarm skill must both be installable in one repository at the same time.

> hexide-lite can be installed side-by-side w/ hexide-swarm and user selects which to use.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H5), 2026-11-30. Status: proposed. Version 1.

Summary: H5

Scope: the hexide-bd repository, the installer and the two skills

## ANC-004

Anchor: The ATM task-close hook must reject a task close when the bead of that task is not closed.

> ATM task close hook would a) verify bd closed (or reject) b) check bd ready for another task 'atm task assign <agent> bead-id'

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H7), 2026-11-30. Status: proposed. Version 1.

Summary: H7

Scope: the hexide-bd repository, the task-close hook of each profile

## ANC-005

Anchor: The ATM task-close hook must deny a task close while the closing agent has an unread ATM message or a pending acknowledgement.

> We could deny close if unread messages/pending acks.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H9), 2026-11-30. Status: proposed. Version 1.

Summary: H9

Scope: the hexide-bd repository, the task-close hook of each profile

## ANC-006

Anchor: Every work bead must have its assignee set when the bead is poured.

> asignee should be assigned at pour.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H10), 2026-11-30. Status: proposed. Version 1.

Summary: H10

Scope: the hexide-bd repository, beads poured by the hexide-planning skill

## ANC-007

Anchor: A crate must have at most one agent working on it at a time.

> max 1-per-crate

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H11), 2026-11-30. Status: proposed. Version 1.

Summary: H11

Scope: the hexide-bd repository, cron dispatch in each profile

## ANC-008

Anchor: A document that hexide-bd references from hexide must land at the same path in the destination repository.

> if hexide-bd references documents from hexide:  a) they should land in the same place on destination repo. b) hexide-bd installer or packager would pull from hexide repo.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H12a), 2026-11-30. Status: proposed. Version 1.

Summary: H12a

Scope: the hexide-bd repository, the installer

## ANC-009

Anchor: The cron of a hexide-bd profile must not exceed 100 lines.

> start w/ 100 for cron, 100 for close hook.

Said by Rand, hexide-bd planning, relayed by arch-ai rev3 (H1a), 2026-11-30. Status: proposed. Version 1.

Summary: H1a

Scope: the hexide-bd repository, the cron script of hexide-lite and of hexide-swarm

Deterministic check to pair with the development gate: wc -l on each hexide-bd profile's cron script is <= 100
