"""Owned start flow (diagrams/task-start.yaml); copied from atm-bd task-start hook."""

import subprocess
import sys
from pathlib import Path

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import BeadNotFound, read, warn
    from .hexide_identity import caller_identity
else:
    from hexide_hook_io import BeadNotFound, read, warn
    from hexide_identity import caller_identity

# atm-bd validates this literal against the registered phase hook timeout.
TIMEOUT_MS = 2500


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
    if not target or bead.get("assignee") != target:
        return Refusal(
            E.TASK_NOT_ASSIGNEE,
            bead=req.task_id,
            agent=bead.get("assignee") or "unassigned",
        )
    return Reply.pass_through()


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_START):
    try:
        stdin = sys.stdin.read() if stdin is None else stdin
        req = types.HookRequest.parse(stdin)
        if isinstance(req, Refusal):
            warn(stdin, req, hook, cwd or Path.cwd(), runner)
            return Reply.pass_through().to_json(hook)
    except Exception as error:
        warn(
            stdin,
            Refusal(E.REQUEST_INVALID, field="request", cause=str(error)),
            hook,
            cwd or Path.cwd(),
            runner,
        )
        return Reply.pass_through().to_json(hook)
    try:
        with caller_identity(req.caller):
            reply = handle(req, (cwd or Path.cwd()).resolve(), runner, hook)
            if isinstance(reply, Refusal):
                warn(stdin, reply, hook, cwd or Path.cwd(), runner)
                reply = Reply.pass_through()
    except BeadNotFound:
        reply = Reply.not_applicable()
    except Exception as error:
        with caller_identity(req.caller):
            warn(
                stdin,
                Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error)),
                hook,
                cwd or Path.cwd(),
                runner,
            )
        reply = Reply.pass_through()
    return reply.to_json(hook)


if __name__ == "__main__":
    event = (
        types.Hook.TASK_ASSIGN
        if sys.argv[1:] == ["task.assign"]
        else types.Hook.TASK_START
    )
    print(run(hook=event))
