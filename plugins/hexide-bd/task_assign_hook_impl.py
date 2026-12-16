"""Owned task.assign routing; owner compared by bare agent name."""

import subprocess

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

from .hexide_hook_io import run_hook, stderr


def handle(req, envelope, cwd, io, bead, name, hook):
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    owner = (bead.get("assignee") or "").split("@")[0]
    if not req.assignee or owner != req.assignee.split("@")[0]:
        return Refusal(
            E.TASK_NOT_ASSIGNEE,
            bead=req.task_id,
            agent=bead.get("assignee") or "unassigned",
        )
    return Reply.pass_through()


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_ASSIGN):
    return run_hook(handle, stdin, cwd, runner, hook, stderr)


if __name__ == "__main__":
    print(run())
