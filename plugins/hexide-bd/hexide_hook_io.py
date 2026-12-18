"""Profile-owned child commands and task ownership."""

import json
import os
from pathlib import Path
import subprocess
import tomllib
from time import monotonic

from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

TIMEOUT = 2.5


def phase_config(cwd, name):
    return tomllib.loads((Path(cwd) / ".atm-bd" / f"phase-{name}.toml").read_text())


def commands(req):
    deadline = monotonic() + TIMEOUT

    def run(args, **kwargs):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(args, TIMEOUT)
        return subprocess.run(
            args,
            **{
                **kwargs,
                "timeout": remaining,
                "env": {**os.environ, "ATM_IDENTITY": req.caller},
            },
        )

    return run


def read(*args, cwd=None, runner=subprocess.run):
    result = runner(args, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)


def owned(req, bead, same):
    """Routed start and assign scripts share the ownership decision."""
    if same:
        return Reply.pass_through()
    return Refusal(
        E.TASK_NOT_ASSIGNEE, bead=req.task_id, agent=bead.assignee or "unassigned"
    )
