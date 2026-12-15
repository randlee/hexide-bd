"""Owned start/assign routing (diagrams/task-start.yaml)."""

import subprocess
import sys

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import run_hook, stderr
else:
    from hexide_hook_io import run_hook, stderr


def handle(req, envelope, cwd, io, bead, name, hook):
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    target = req.assignee if hook == types.Hook.TASK_ASSIGN else req.caller
    owner = (bead.get("assignee") or "").split("@")[0]
    if not target or owner != target.split("@")[0]:
        return Refusal(
            E.TASK_NOT_ASSIGNEE,
            bead=req.task_id,
            agent=bead.get("assignee") or "unassigned",
        )
    return Reply.pass_through()


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_START):
    return run_hook(handle, stdin, cwd, runner, hook, stderr)


if __name__ == "__main__":
    event = (
        types.Hook.TASK_ASSIGN
        if sys.argv[1:] == ["task.assign"]
        else types.Hook.TASK_START
    )
    print(run(hook=event))
