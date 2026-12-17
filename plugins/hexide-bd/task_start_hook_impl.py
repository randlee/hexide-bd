"""Owned task.start routing (diagrams/task-start.yaml)."""

from functools import partial

import atm_bd_types as types

from .hexide_hook_io import owned, run_hook
from .hexide_names import same_agent


def handle(req, envelope, cwd, io, bead, name, hook):
    who = envelope["caller"]
    owner = bead.get("assignee")
    return owned(
        req, bead, same_agent(owner, who["identity"], who["team"], envelope["team"])
    )


run = partial(run_hook, handle, hook=types.Hook.TASK_START, passive=True)

if __name__ == "__main__":
    print(run())
