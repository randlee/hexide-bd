"""Owned task.start routing (diagrams/task-start.yaml)."""

import subprocess

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

from .hexide_hook_io import run_hook
from .hexide_names import same_agent


def handle(req, envelope, cwd, io, bead, name, hook):
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    owner, caller = bead.get("assignee"), envelope["caller"]
    if not same_agent(owner, caller["identity"], caller["team"], envelope["team"]):
        return Refusal(
            E.TASK_NOT_ASSIGNEE, bead=req.task_id, agent=owner or "unassigned"
        )
    return Reply.pass_through()


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_START):
    return run_hook(handle, stdin, cwd, runner, hook)


if __name__ == "__main__":
    print(run())
