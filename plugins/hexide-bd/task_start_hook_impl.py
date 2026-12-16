"""Owned start/assign routing (diagrams/task-start.yaml)."""

import subprocess
import sys

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

from .hexide_hook_io import run_hook


def handle(req, envelope, cwd, io, bead, name, hook):
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    owner = bead.get("assignee") or ""
    agent, _, team = owner.partition("@")
    if hook == types.Hook.TASK_ASSIGN:
        ok = agent == (req.assignee or "").split("@")[0]
    else:  # bd `name` or `name@team`; a bare name is on the hook's own team
        caller = envelope["caller"]
        ok = (agent, team or envelope["team"]) == (caller["identity"], caller["team"])
    if not owner or not ok:
        return Refusal(
            E.TASK_NOT_ASSIGNEE, bead=req.task_id, agent=owner or "unassigned"
        )
    return Reply.pass_through()


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_START):
    return run_hook(handle, stdin, cwd, runner, hook)


if __name__ == "__main__":
    event = (
        types.Hook.TASK_ASSIGN
        if sys.argv[1:] == ["task.assign"]
        else types.Hook.TASK_START
    )
    print(run(hook=event))
