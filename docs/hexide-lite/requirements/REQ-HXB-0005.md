# Requirement: hexide-lite never spawns or stops an agent

**Status:** Draft  
**Version:** 0.1.0  
**Created:** 2026-11-30  
**Last Updated:** 2026-11-30  
**Owner:** Rand Lee  

---

## REQ-HXB-0005: hexide-lite never spawns or stops an agent

**Status:** Draft  

### Requirement Statement

Definitions: hexide-lite is the profile of hexide-bd for small tasks or phases run with no agent spawning. The hexide-lite close hook is the task-close hook of that profile. The hexide-lite cron is the small periodic job of that profile that dispatches beads assigned to a team-mate. Like the hexide-lite close hook, the cron returns ATM commands for ATM to run and does not run their effects itself. A command launches or stops an agent when running it starts a new agent process or ends a running one; this is one kind of command. Handing a bead to an agent that is already running, such as with `atm task assign`, launches no agent and stops none.

**MUST NOT statements:**

- The commands the hexide-lite close hook returns MUST NOT include a command that launches or stops an agent.
- The commands the hexide-lite cron returns MUST NOT include a command that launches or stops an agent.

### Rationale

The owner's 13:12 statement describes hexide-lite as "running hexide process w/ no agent spawning", and locked anchor ANC-002 says the hexide-lite profile must not spawn an agent. The owner describes hexide-lite as the profile for easy, small tasks or phases where the user wants slower, more hands-on control.

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on a task close with a ready bead assigned to a team-mate, and observes that no returned command launches or stops an agent.
- [ ] A test runs the hexide-lite cron once with a ready bead assigned to a team-mate, and observes that no returned command launches or stops an agent.