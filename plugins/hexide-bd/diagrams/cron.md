# cron (one tick): flow

Rendered by sc-compose from `cron.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["cron (one tick)"]
  start --> stop_request
  stop_request["cron.stop?"]
  profile["installed lite or swarm profile?"]
  cache["live bd ready succeeds? (Rand 18:44)"]
  phase["bead belongs to this phase?"]
  ready["ready: open, blockers closed, no open ATM task?"]
  template["poured assignment template present?"]
  roster["named assignee on the ATM roster?"]
  worktree["wave branch worktree found (or no branch lookup needed)?"]
  load["assignee under 2x max open (read from atm)?"]
  assign["action<br/>task.assign"]
  done["none"]
  stopped["none"]
  stop_request -->|"stop"| stopped
  stop_request -->|"tick"| profile
  profile -->|"swarm"| cache
  profile -->|"lite"| cache
  cache -->|"fails"| done
  cache -->|"ok"| phase
  phase -->|"other phase"| done
  phase -->|"this phase"| ready
  ready -->|"no"| done
  ready -->|"yes"| template
  template -->|"no template"| done
  template -->|"present"| roster
  roster -->|"assignee not on roster"| done
  roster -->|"on roster"| load
  worktree -->|"missing"| done
  worktree -->|"found or no branch"| assign
  load -->|"at cap"| done
  load -->|"under"| worktree
  style assign fill:#dcfae6,stroke:#067647
  style done fill:#dcfae6,stroke:#067647
  style stopped fill:#dcfae6,stroke:#067647
```