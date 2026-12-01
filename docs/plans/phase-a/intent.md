# Intent - hexide-bd phase-a

Written 2026-11-30 by arch-ai@sc-ai (draft), placed by hex-lead@hexide-bd. **Status: draft, not approved by Rand.** One page at most. This is the "why" that frames every anchor beneath it; Jev questions are judged against anchors, not against this document, so keep it short and let the anchors carry the testable facts.

## What this plan is for

The hexide-bd repository holds the skills that run the Hexide process on beads and ATM: hexide-planning, hexide-lite and hexide-swarm. hexide-lite runs the process with the agents already on the team and no agent spawning, and reaches release first; hexide-swarm adds agent launch and swarm checks and is built in parallel.

## What success looks like

- A wave runs to its end without the lead assigning a task by hand, because the task-close hook and the cron assign the next bead.
- One plan from hexide-planning runs under either profile.
- Hooks and cron stay within their line limits.
- Shared rules are cited from atm-bd records, not restated.

## What is deliberately out of scope

- Architecture guidelines and skills that do not involve ATM or beads (they stay in the hexide repository).

## Anchors

Anchors for this plan live in `anchors.json` (record of truth) and are rendered to `anchors.md`. Requirements and ADRs that govern this plan are listed there too, under their own IDs.
