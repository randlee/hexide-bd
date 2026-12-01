# hexide-lite task-close hook: signatures and test list

Status: design only. No code until REQ-HXB-0002, 0004 and 0005 pass (H0; PR #10).
Records: REQ-HXB-0001 to 0005 and NFR-HXB-0001 (hexide-bd), plus atm-bd's REQ-ABT-0006, 0010, 0011, 0017 and REQ-ABL-0001 to 0004 and 0006 to 0009, at atm-bd develop b71c53b. Look ids up as `plugins/hexide-bd/skills/hexide-planning/references/records.md` says.

## Shape

The profile manifest maps the hook to one script (REQ-ABT-0017): `"task.close" = "scripts/hexide-lite-task-close-hook.py"`. The script is at most 100 lines (NFR-HXB-0001, counted with `wc -l`) and is in three parts:

1. **Edge.** Read stdin, `HookRequest.parse` (REQ-ABT-0011), call `decide`, then print `HookReply.to_json` (REQ-ABT-0010).
2. **Ports.** Read-only adapters over `bd` and `atm`. Each is one function that returns a typed value or a read failure.
3. **Core.** One pure function, `decide`. It has no I/O, takes everything it needs as values, and returns a `HookReply`.

The hook writes nothing to a file (REQ-ABL-0009). All state is read on each call from bd and ATM.

## Signatures

```python
# Ports (adapters run bd/atm; tests pass fakes)
class Reads(Protocol):
    def bead(self, bead_id: str) -> Bead | NotABead | ReadFailure: ...          # REQ-ABL-0006
    def phase_file(self, phase: str) -> PhaseFile | ReadFailure: ...            # REQ-ABL-0004, 0006
    def parent_chain(self, bead_id: str) -> list[str] | Cycle | ReadFailure: ...  # REQ-ABL-0003, 0007
    def inbox(self, agent: str) -> Inbox | ReadFailure: ...                     # unread, pending_ack counts; REQ-HXB-0003
    def ready(self) -> list[Bead] | ReadFailure: ...                            # `bd ready` order; REQ-HXB-0004
    def in_progress(self) -> list[Bead] | ReadFailure: ...                      # crate busy check; REQ-HXB-0001

# Core
def decide(req: HookRequest, reads: Reads) -> HookReply: ...
def owning_phase(chain: list[str], phase: PhaseFile) -> bool: ...              # REQ-ABL-0003: chain reaches root
def crate_of(bead: Bead, chain: list[str]) -> str: ...                         # REQ-HXB-0001: parent feature bead's crate
def next_bead(agent: str, ready: list[Bead], busy_crates: set[str]) -> Bead | None: ...  # REQ-HXB-0004, 0001
def assign(agent: str, bead: Bead) -> HookAction: ...                          # `atm task assign <agent> <bead-id>`
```

## The order inside `decide`

1. Task id is not a bead id: `not-applicable` (REQ-ABL-0006).
2. A read fails: `refused`, naming the read (REQ-ABL-0006). A parent-chain cycle: `refused` (REQ-ABL-0007).
3. The chain does not reach this phase's root, or the phase's profile is not `hexide-lite`: `not-applicable` (REQ-ABL-0003, 0004).
4. The bead is not closed: `refused`, with the fix from the fix lookup (REQ-HXB-0002, REQ-ABT-0006).
5. The closing agent has an unread message or a pending ack: `refused` (REQ-HXB-0003).
6. Otherwise: `handled`. Its actions are `[assign(agent, next)]` when `next_bead` finds a bead, and otherwise none (REQ-HXB-0004, REQ-ABL-0008). No action launches or stops an agent (REQ-HXB-0005).

## Gaps to settle before code (atm-bd)

- **ErrorId for step 4.** `ErrorId` has `BEAD_CLOSED` (the opposite case) but nothing for "bead not closed at task close". The fix lookup (REQ-ABT-0006) needs an id to return a fix for. Ask ab-lead for one id, for example `BEAD_OPEN`.
- **ErrorId for step 5.** There is no id for "unread messages or pending ack". Ask ab-lead, for example `INBOX_NOT_CLEAR`.
- **`handled` with no actions.** REQ-ABT-0010 requires 1 to 32 actions. When there is no next bead, the answer must be `pass-through`, not `handled` with an empty list. Confirm this with arch-ai; REQ-HXB-0004 says "when one exists".

## Test list

All tests are deterministic. Each drives `decide` with a fake `Reads` built from literal values, with no subprocess, clock, sleep or ordering dependency (global rule: no flaky tests). The edge gets one test that pipes a fixed JSON request through the script with fake ports injected.

| # | Given (fake reads) | Expect | Record |
|---|---|---|---|
| 1 | task id not a bead id | `not-applicable` | REQ-ABL-0006 |
| 2 | bead read fails | `refused`, names the bead read | REQ-ABL-0006 |
| 3 | phase file read fails | `refused`, names the phase-file read | REQ-ABL-0006 |
| 4 | parent chain has a cycle | `refused` | REQ-ABL-0007 |
| 5 | chain stops at a bead with no parent, not the root | `not-applicable` | REQ-ABL-0003, 0007 |
| 6 | phase profile `hexide-swarm` | `not-applicable` | REQ-ABL-0004 |
| 7 | bead status `open` (and each other non-closed status) | `refused` with the lookup's fix | REQ-HXB-0002, REQ-ABT-0006 |
| 8 | bead closed, 1 unread message | `refused` | REQ-HXB-0003 |
| 9 | bead closed, 1 pending ack | `refused` | REQ-HXB-0003 |
| 10 | bead closed, inbox clear, two ready beads for the agent | `handled`, one action `atm task assign <agent> <first in bd ready order>` | REQ-HXB-0004 |
| 11 | ready bead assigned to another agent only | no assign for it | REQ-HXB-0001 |
| 12 | ready bead in a crate with another bead `in_progress` | no assign for it | REQ-HXB-0001 |
| 13 | ready bead in another phase | no assign for it | REQ-HXB-0004, REQ-ABL-0003 |
| 14 | no next bead | `pass-through` (pending the gap above) | REQ-HXB-0004, REQ-ABT-0010 |
| 15 | every reply from 1 to 14 | no action launches or stops an agent | REQ-HXB-0005 |
| 16 | malformed stdin (edge) | `refused` with `REQUEST_INVALID` | REQ-ABT-0011 |
| 17 | any path | the fake records no write | REQ-ABL-0009 |
| 18 | script file | `wc -l` is at most 100 | NFR-HXB-0001 |
