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

Definitions: hexide-lite is the profile of hexide-bd for small tasks or phases run with no agent spawning. The hexide-lite cron is the small periodic job of that profile that dispatches beads assigned to a team-mate. Like the task-close hook, the cron returns ATM commands for ATM to run and does not run their effects itself. A hexide-lite caller is either of these two: the hexide-lite task-close hook and the hexide-lite cron. An agent session is one running process of an agent, such as a Claude Code or Codex session. An agent-session command is a command that, when run, starts a new agent session or ends a running one. Handing a bead to an agent that is already running, such as with `atm task assign`, is not an agent-session command.

**MUST NOT statements:**

- The commands returned by each hexide-lite caller MUST NOT include an agent-session command.

### Rationale

The owner's 13:12 statement describes hexide-lite as "running hexide process w/ no agent spawning", and locked anchor ANC-002 says the hexide-lite profile must not spawn an agent. The owner describes hexide-lite as the profile for easy, small tasks or phases where the user wants slower, more hands-on control.

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on a task close, and the hexide-lite cron once, each with a ready bead assigned to a team-mate, and observes that no returned command starts or ends an agent session.