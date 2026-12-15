"""Owned start flow (diagrams/task-start.yaml); copied from atm-bd task-start hook."""

import json
import subprocess
import sys
from pathlib import Path

from atm_bd.hook_protocol import answer_doctor

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import BeadNotFound, read, stderr
    from .hexide_identity import caller_identity
else:
    from hexide_hook_io import BeadNotFound, read, stderr
    from hexide_identity import caller_identity


def handle(req, cwd, io=subprocess.run, hook=types.Hook.TASK_START):
    bead = read("bd", "show", req.task_id, "--json", cwd=cwd, runner=io)[0]
    name = (bead.get("metadata") or {}).get("phase")
    if name != req.phase or not isinstance(name, str) or Path(name).name != name:
        return Reply.not_applicable()
    if not (cwd / ".atm-bd" / f"phase-{name}.toml").is_file():
        return Reply.not_applicable()
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    target = req.assignee if hook == types.Hook.TASK_ASSIGN else req.caller
    owner = (bead.get("assignee") or "").split("@")[0]  # comp@sc-compose is comp
    if not target or owner != target.split("@")[0]:
        return Refusal(
            E.TASK_NOT_ASSIGNEE,
            bead=req.task_id,
            agent=bead.get("assignee") or "unassigned",
        )
    return Reply.pass_through()


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_START):
    try:
        stdin = sys.stdin.read() if stdin is None else stdin
        if (reply := answer_doctor(stdin)) is not None:
            return json.dumps(reply)
        req = types.HookRequest.parse(stdin)
    except Exception as error:
        req = Refusal(E.REQUEST_INVALID, field="request", cause=str(error))
    if isinstance(req, Refusal):
        return stderr(req.message(hook))
    try:
        with caller_identity(req.caller):
            reply = handle(req, (cwd or Path.cwd()).resolve(), runner, hook)
    except BeadNotFound:
        reply = Reply.not_applicable()
    except Exception as error:
        reply = Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
    if isinstance(reply, Refusal):
        return stderr(reply.message(hook))
    return reply.to_json(hook)


if __name__ == "__main__":
    event = (
        types.Hook.TASK_ASSIGN
        if sys.argv[1:] == ["task.assign"]
        else types.Hook.TASK_START
    )
    print(run(hook=event))
