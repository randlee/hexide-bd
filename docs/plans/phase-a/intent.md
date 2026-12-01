# Intent — hexide-bd Phase A

Written 2026-11-30 by arch-ai@sc-ai (draft), placed by hex-lead@hexide-bd. **Status: draft, not approved by Rand.**

## What this plan is for

**Hexide is hexagonal architecture (ports and adapters) with onion-style layering, plus four rules: flat layers, data over code, errors as values, and one source of truth.**

Phase A creates an ATM + beads orchestration skill pack and associated tools for autonomously developing and improving projects that adopt Hexide. Documented architecture decisions (ADRs), functional requirements (REQs), and nonfunctional requirements (NFRs) define what the orchestration must achieve and the constraints it must respect.

The hexide-bd repository holds **hexide-planning**, **hexide-lite**, **hexide-swarm**, and their supporting tools. hexide-planning produces a common plan grounded in those records. hexide-lite executes it with agents already on the team, without spawning agents, and reaches release first. hexide-swarm adds agent launch and swarm checks and is built in parallel.

The purpose is to carry work from documented intent through implementation, verification, and correction with minimal routine intervention from the lead. Optimization means improving the project against its documented goals and constraints, with evidence traceable to the governing records.

## What success looks like

- One plan from hexide-planning runs under either execution profile.
- A wave runs to completion without the lead assigning each task by hand; the task-close hook and cron assign the next eligible bead.
- Work and verification evidence trace back to governing ADR, REQ, and NFR records; gaps and departures are surfaced for resolution.
- Hooks and cron stay within their documented line limits.
- Shared orchestration rules are cited from atm-bd records rather than restated.

## What is deliberately out of scope

Architecture guidelines and skills that do not involve ATM or beads remain in the hexide repository.

## Anchors

`anchors.json` is the record of truth for this plan’s anchors and is rendered to `anchors.md`. Governing ADR, REQ, and NFR records are listed there under their own IDs. Anchors carry the testable facts; Jev questions are judged against those anchors.
