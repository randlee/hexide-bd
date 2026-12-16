"""Owned start/assign routing (diagrams/task-start.yaml)."""

import json
import subprocess
import sys
from pathlib import Path

import atm_bd_types as types
from atm_bd.hook_protocol import answer_doctor
from atm_bd_types import ErrorId as E
from atm_bd_types import HookReply as Reply
from atm_bd_types import Refusal

from .hexide_hook_io import BeadNotFound, phase_bead, run_hook, stderr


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
    if hook == types.Hook.TASK_ASSIGN:
        return run_hook(handle, stdin, cwd, runner, hook, stderr)
    raw = sys.stdin.read() if stdin is None else stdin
    try:
        if (reply := answer_doctor(raw)) is not None:
            return json.dumps(reply)
        req = types.HookRequest.parse(raw)
    except Exception as error:
        req = Refusal(E.REQUEST_INVALID, field="request", cause=str(error))
    if isinstance(req, Refusal):
        return Reply.refused(req).to_json(hook)
    try:
        root = (cwd or Path.cwd()).resolve()
        scoped = phase_bead(req, root, runner)
        reply = (
            handle(req, json.loads(raw), root, runner, *scoped, hook)
            if scoped
            else None
        )
    except BeadNotFound:
        reply = None
    except Exception as error:
        reply = Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
    if isinstance(reply, Refusal):
        return Reply.refused(reply).to_json(hook)
    return (reply or Reply.not_applicable()).to_json(hook)


if __name__ == "__main__":
    event = (
        types.Hook.TASK_ASSIGN
        if sys.argv[1:] == ["task.assign"]
        else types.Hook.TASK_START
    )
    print(run(hook=event))
