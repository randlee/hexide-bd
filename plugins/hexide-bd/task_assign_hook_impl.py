"""Owned task.assign routing (diagrams/task-assign.yaml)."""

from functools import partial

import atm_bd_types as types

from .hexide_hook_io import owned, run_hook
from .hexide_names import same_agent


def handle(req, envelope, cwd, io, bead, name, hook):
    # Workaround: atm-bd HookRequest.assignee() drops to.team (https://github.com/randlee/atm-bd/issues/449); remove when it lands.
    agent, _, team = (req.assignee or "").partition("@")
    hook_team = envelope["team"]
    same = same_agent(bead.get("assignee"), agent, team or hook_team, hook_team)
    return owned(req, bead, same)


run = partial(run_hook, handle, hook=types.Hook.TASK_ASSIGN, passive=True)

if __name__ == "__main__":
    print(run())
