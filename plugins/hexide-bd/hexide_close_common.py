"""Shared close policy after routing and model validation."""

from pathlib import Path
from subprocess import SubprocessError

from atm_bd_types import (
    ErrorId as E,
)
from atm_bd_types import (
    HookAction,
    Refusal,
    same_agent,
)
from atm_bd_types import (
    HookReply as Reply,
)

from .hexide_hook_io import commands, read


def close_actions(req):
    return [HookAction.close_original(req), HookAction.cron_trigger(req.phase)]


def inbox(req, cwd, io):
    counts = read(
        "atm",
        "list",
        f"{req.caller}@{req.caller_team}",
        "--json",
        "--limit",
        "1",
        cwd=cwd,
        runner=io,
    )["bucket_counts"]
    unread, pending = counts["unread"], counts["pending_ack"]
    if unread != 0 or pending != 0:
        return Refusal(E.INBOX_NOT_CLEAR, unread=str(unread), pending_ack=str(pending))


def refused(req, variables, beads):
    bead = beads[req.task_id]
    if bead.status in ("in_progress", "hooked") and same_agent(
        bead.assignee, req.caller, req.caller_team, req.team
    ):
        return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id)
    return Reply.handled(close_actions(req))


def close(req, variables, beads, verify):
    cwd, io = Path.cwd(), commands(req)
    try:
        if (refusal := verify(cwd, io)) is not None:
            return refusal
        if not variables.certify:
            bead = beads[req.task_id]
            if bead.status != "closed" and same_agent(
                bead.assignee, req.caller, req.caller_team, req.team
            ):
                return Refusal(E.BEAD_NOT_CLOSED, bead=req.task_id)
        return inbox(req, cwd, io) or Reply.handled(close_actions(req))
    except (OSError, RuntimeError, ValueError, SubprocessError) as error:
        return Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
