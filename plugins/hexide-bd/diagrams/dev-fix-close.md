# Typed request, this phase's dev/fix bead: flow

Rendered by sc-compose from `dev-fix-close.yaml` with `flow.md.j2`. Do not edit; edit the data file and re-render.

```mermaid
flowchart TD
  start["Typed request, this phase's dev/fix bead"]
  start --> request
  request["Request parses?"]
  outcome["Match task_op.outcome"]
  verify["Plugin verifies (evidence method: decodes typed git sha)#lt;br/#gt;lite: + stack evidence"]
  closed["Bead closed?#lt;br/#gt;No: reject, remedy"]
  inbox["Inbox clear?#lt;br/#gt;No: reject, nag"]
  claim["Caller still holds claim?#lt;br/#gt;Yes: reject, set bead open"]
  accept["Accept<br/>close the task + atm cron trigger --phase #lt;x#gt;"]
  accept_kept["Accept: Assignee kept; lead may reassign<br/>close the task + atm cron trigger --phase #lt;x#gt;"]
  invalid["refused: REQUEST_INVALID: report to the lead"]
  request -->|"no"| invalid
  request -->|"yes"| outcome
  outcome -->|"completed"| verify
  outcome -->|"refused #124; cancelled"| claim
  verify -->|" "| closed
  closed -->|" "| inbox
  inbox -->|" "| accept
  claim -->|" "| accept_kept
  style accept fill:#dcfae6,stroke:#067647
  style accept_kept fill:#dcfae6,stroke:#067647
  style invalid fill:#fde2e1,stroke:#b42318
```