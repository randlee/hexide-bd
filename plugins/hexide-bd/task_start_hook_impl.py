"""Ownership only for task.start and task.assign (Rand's close-hook page)."""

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

TIMEOUT_MS = 2500


def run(stdin=None, cwd=None, runner=subprocess.run, hook=types.Hook.TASK_START):
    stdin = sys.stdin.read() if stdin is None else stdin
    root = cwd or Path.cwd()
    try:
        req = types.HookRequest.parse(stdin)
        if isinstance(req, Refusal):
            return Reply.pass_through().to_json(hook)
        with caller_identity(req.caller):
            bead = read("bd", "show", req.task_id, "--json", cwd=root, runner=runner)[0]
            if bead.get("assignee") != req.caller:
                refusal = Refusal(
                    E.TASK_NOT_ASSIGNEE,
                    bead=req.task_id,
                    agent=bead.get("assignee") or "unassigned",
                )
                warn(stdin, refusal, hook, root, runner)
    except BeadNotFound:
        return Reply.not_applicable().to_json(hook)
    except Exception:
        pass
    return Reply.pass_through().to_json(hook)


if __name__ == "__main__":
    print(run())
