# Phase simulation field map (work in progress)

The controlled simulation is `plugins/hexide-bd/tests/test_phase_simulation.py`. It renders the shipped wave and wave-end formulas through the existing compose preview harness; it uses a fake bead cache and controlled ATM and git responses. The ownership hook is copied from PR #131 into `tests/fixtures/ownership_hook_131.py`. It does not access a live beads database or daemon. The current run covers one dev item, the wave-end review/QA/triage, one finding, a next-wave fix, phase-scoped hook calls, cron assignment and bottom-up closes. This is not yet the full phase or landing simulation.

| Field | Writer in the exercised source | Reader in the exercised source |
| --- | --- | --- |
| bead id / task_id | Compose formula step id; ATM assignment | cron matching open tasks; task.assign, task.start, task.close and QA finding read |
| metadata.phase | Wave and wave-end formulas | phase scope, ownership and close hooks |
| phase-<phase> label | Wave and wave-end formulas | phase-scoped cache |
| stage label | Wave and wave-end formulas; reviewer/QA finding instructions | ownership and close routing; cache stage |
| bead status | simulated agents; cache close | cron readiness, parent close and close-hook ownership check |
| assignee | formula work item, reviewer, quality and architect variables | cron cap and target; ownership and close hooks |
| parent-child dependency | compose attach / simulated phase and finding pour | cron parent closure; QA close finding ownership |
| blocks dependency | formula `needs`; simulated blocking fix | cron readiness and parent close |
| priority | cache bead data (controlled input in simulation) | cron assignment ordering |
| open ATM task state and assignee | ATM task list (controlled input) | cron duplicate prevention and load cap |
| members[].extra.max_tasks | ATM roster (controlled input; unset is 1) | cron cap, multiplied by two |
| QA findings list / finding id | simulated QA close report | QA close reads each finding bead |
| QA finding stage and parent | QA/reviewer filing instructions | QA close requires a stage:finding child of the QA bead |
| metadata.prompt | Wave, wave-end and phase-end formulas name the plan-rendered per-bead assignment | Cache and cron return it as the ATM task.assign File source |
| fix evidence SHA | simulated dev close report | dev/fix close verifies the commit exists |
| inbox unread / pending_ack | ATM list (controlled input) | completed dev/fix and QA close |
| branch, worktree, base_commit | wave formula | carried in work metadata; the simple cron and hooks do not read them |
| wave, mode, frozen_commit, report_bead | wave-end formula | review and triage context; the simple cron and hooks do not read them |

Tracked gaps: hxd-mn0, hxd-bpk, hxd-s7i, hxd-ecg (related to hxd-rbs).
