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

**MUST NOT statements:**

- The commands the hexide-lite close hook returns MUST NOT include a command that launches or stops an agent.
- The commands the hexide-lite cron returns MUST NOT include a command that launches or stops an agent.

### Rationale

The owner's 13:12 statement describes hexide-lite as "running hexide process w/ no agent spawning", and locked anchor ANC-002 says the hexide-lite profile must not spawn an agent. The owner describes hexide-lite as the profile for easy, small tasks or phases where the user wants slower, more hands-on control.

### Success Criteria

**Acceptance Criteria:**

- [ ] A test runs the hexide-lite task-close hook on a task close with a ready bead assigned to a team-mate, and observes that no returned command launches or stops an agent.
- [ ] A test runs the hexide-lite cron once with a ready bead assigned to a team-mate, and observes that no returned command launches or stops an agent.