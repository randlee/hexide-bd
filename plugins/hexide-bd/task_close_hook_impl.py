"""task.close entry: one match on stage selects dev_fix_task_close or qa_task_close."""

import json
import subprocess
import sys
from pathlib import Path

from atm_bd.hook_protocol import answer_doctor

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from . import dev_fix_task_close as dev, qa_task_close as qa
    from .hexide_hook_io import BeadNotFound, read
    from .hexide_identity import caller_identity
else:
    import dev_fix_task_close as dev
    import qa_task_close as qa
    from hexide_hook_io import BeadNotFound, read
    from hexide_identity import caller_identity

STAGES = (
    "stage:qa",
    "stage:findings-audit",
    "stage:dev",
    "stage:fix",
    "stage:plan",
    "stage:review",
    "stage:triage",
    "stage:land",
)


def handle(req, envelope, cwd, io=subprocess.run):
    bead = read("bd", "show", req.task_id, "--json", cwd=cwd, runner=io)[0]
    name = (bead.get("metadata") or {}).get("phase")
    if name != req.phase or not isinstance(name, str) or Path(name).name != name:
        return Reply.not_applicable()
    if not (cwd / ".atm-bd" / f"phase-{name}.toml").is_file():
        return Reply.not_applicable()
    labels = bead.get("labels") or []
    stage = next((s for s in STAGES if s in labels), None)
    match stage:
        case "stage:qa" | "stage:findings-audit":
            return qa.handle(req, envelope, cwd, io, bead, name)
        case "stage:dev" | "stage:fix":
            return dev.handle(req, envelope, cwd, io, bead, name)
        case (
            "stage:plan" | "stage:review" | "stage:triage" | "stage:land"
        ):  # report closes: close the task, wake the cron
            return Reply.handled(
                [
                    types.HookAction.close_original(req),
                    types.HookAction.cron_trigger(name),
                ]
            )
        case _:
            return Reply.not_applicable()


def run(stdin=None, cwd=None, runner=subprocess.run):
    try:
        stdin = sys.stdin.read() if stdin is None else stdin
        if (reply := answer_doctor(stdin)) is not None:
            return json.dumps(reply)
        req = types.HookRequest.parse(stdin)
        if isinstance(req, Refusal):
            return Reply.refused(req).to_json(types.Hook.TASK_CLOSE)
    except Exception as error:
        failure = Refusal(E.REQUEST_INVALID, field="request", cause=str(error))
        return Reply.refused(failure).to_json(types.Hook.TASK_CLOSE)
    try:
        root = (cwd or Path.cwd()).resolve()
        with caller_identity(req.caller):
            reply = handle(req, json.loads(stdin), root, runner)
            if isinstance(reply, Refusal):
                reply = Reply.refused(reply)
    except BeadNotFound:
        reply = Reply.not_applicable()
    except Exception as error:
        failure = Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
        reply = Reply.refused(failure)
    return reply.to_json(types.Hook.TASK_CLOSE)


if __name__ == "__main__":
    print(run())
