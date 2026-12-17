"""Owned task.assign routing (diagrams/task-assign.yaml)."""

from functools import partial

import atm_bd_types as types

from .hexide_hook_io import owned, run_hook
from .hexide_names import same_agent


def handle(req, envelope, cwd, io, bead, name, shown):
    # Workaround: atm-bd HookRequest.assignee() drops to.team (https://github.com/randlee/atm-bd/issues/449); a bare target is the hook team until it lands.
    team = envelope["team"]
    same = same_agent(bead.get("assignee"), req.assignee or "", team, team)
    return owned(req, bead, same)


run = partial(run_hook, handle, hook=types.Hook.TASK_ASSIGN)

if __name__ == "__main__":
    print(run())
