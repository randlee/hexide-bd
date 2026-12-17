"""Owned start/assign routing (diagrams/task-start.yaml and task-assign.yaml)."""

import subprocess
import sys

import atm_bd_types as types

from .hexide_hook_io import owned, run_hook
from .hexide_names import same_agent


def handle(req, envelope, cwd, io, bead, name, hook):
    who, hook_team = envelope["caller"], envelope["team"]
    if hook == types.Hook.TASK_ASSIGN:
        # Workaround: atm-bd HookRequest.assignee() drops to.team (https://github.com/randlee/atm-bd/issues/449); remove when it lands.
        agent, _, team = (req.assignee or "").partition("@")
    else:
        agent, team = who["identity"], who["team"]
    same = same_agent(bead.get("assignee"), agent, team or hook_team, hook_team)
    return owned(req, bead, same)


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_START):
    return run_hook(handle, stdin, cwd, runner, hook)


if __name__ == "__main__":
    event = types.Hook.TASK_START
    if sys.argv[1:] == ["task.assign"]:
        event = types.Hook.TASK_ASSIGN
    print(run(hook=event))
