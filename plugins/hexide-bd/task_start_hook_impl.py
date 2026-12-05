"""Owned start flow (diagrams/task-start.yaml); copied from atm-bd task-start hook."""

import subprocess
import sys
from pathlib import Path

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import BeadNotFound, read
    from .hexide_identity import caller_identity
else:
    from hexide_hook_io import BeadNotFound, read
    from hexide_identity import caller_identity

# atm-bd validates this literal against the registered phase hook timeout.
TIMEOUT_MS = 2500


def handle(req, cwd, io=subprocess.run):
    bead = read("bd", "show", req.task_id, "--json", cwd=cwd, runner=io)[0]
    name = (bead.get("metadata") or {}).get("phase")
    if name != req.phase or not isinstance(name, str) or Path(name).name != name:
        return Reply.not_applicable()
    if not (cwd / ".atm-bd" / f"phase-{name}.toml").is_file():
        return Reply.not_applicable()
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    if bead.get("assignee") != req.caller:
        return Reply.refused(
            Refusal(
                E.TASK_NOT_ASSIGNEE,
                bead=req.task_id,
                agent=bead.get("assignee") or "unassigned",
            )
        )
    return Reply.pass_through()


def run(stdin=None, cwd=None, runner=subprocess.run):
    try:
        stdin = sys.stdin.read() if stdin is None else stdin
        req = types.HookRequest.parse(stdin)
        if isinstance(req, Refusal):
            return req_reply(req)
    except Exception as error:
        return req_reply(Refusal(E.REQUEST_INVALID, field="request", cause=str(error)))
    try:
        with caller_identity(req.caller):
            reply = handle(req, (cwd or Path.cwd()).resolve(), runner)
    except BeadNotFound:
        reply = Reply.not_applicable()
    except Exception as error:
        reply = Reply.refused(
            Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
        )
    return reply.to_json(types.Hook.TASK_START)


def req_reply(refusal):
    return Reply.refused(refusal).to_json(types.Hook.TASK_START)


if __name__ == "__main__":
    print(run())
