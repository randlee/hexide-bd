"""Shared hook protocol, phase scope and child-command boundary."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib
from time import monotonic

from atm_bd.bd import Bd, BdError
from atm_bd.hook_protocol import answer_doctor
import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal


class BeadNotFound(Exception):
    """The bd show command reported that the requested issue does not exist."""


def show(ids, cwd, runner):
    # Bd.ids omits hooked/pinned until fixed: https://github.com/randlee/atm-bd/issues/448
    try:
        return Bd(
            cwd, timeout=2.5, runner=lambda args, **kw: runner(tuple(args), **kw)
        ).show(ids)
    except BdError as error:
        # Typed missing IDs are absent: https://github.com/randlee/atm-bd/issues/414
        if "no issue" in str(error.__cause__).lower():
            raise BeadNotFound(ids[-1]) from error
        raise RuntimeError(str(error.__cause__)) from error


def read(*args, cwd=None, runner=subprocess.run):
    result = runner(args, cwd=cwd, capture_output=True, text=True, timeout=2.5)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)


def phase_bead(req, cwd, io):
    bead = show([req.task_id], cwd, io)[0]
    name = (bead.get("metadata") or {}).get("phase")
    if name != req.phase or not isinstance(name, str) or Path(name).name != name:
        return None
    return (bead, name) if (cwd / ".atm-bd" / f"phase-{name}.toml").is_file() else None


def owned(req, bead, same):
    """Stage-labelled bead: pass-through for its assignee, else TASK_NOT_ASSIGNEE."""
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    if same:
        return Reply.pass_through()
    agent = bead.get("assignee") or "unassigned"
    return Refusal(E.TASK_NOT_ASSIGNEE, bead=req.task_id, agent=agent)


def hexide_phase(raw, cwd):
    """The request phase's registered file names a hexide-bd profile."""
    phase = Path(json.loads(raw)["phase"]).name
    path = (cwd or Path.cwd()).resolve() / ".atm-bd" / f"phase-{phase}.toml"
    return tomllib.loads(path.read_text())["plugin"]["profile"].startswith("hexide-bd")


def run_hook(
    handle,
    stdin=None,
    cwd=None,
    runner=subprocess.run,
    hook=types.Hook.TASK_CLOSE,
    passive=False,
    certify=None,
):
    deadline = monotonic() + 2.5
    raw = ""
    try:
        raw = sys.stdin.read() if stdin is None else stdin
        if (reply := answer_doctor(raw)) is not None:
            return json.dumps(reply)
        if passive and not hexide_phase(raw, cwd):
            return Reply.not_applicable().to_json(hook)
        req = types.HookRequest.parse(raw)
    except Exception as error:
        req = Refusal(E.REQUEST_INVALID, field="request", cause=str(error))
    if isinstance(req, Refusal):
        reply = Reply.not_applicable() if passive else req
    else:
        try:
            root = (cwd or Path.cwd()).resolve()

            def io(args, **kwargs):
                remaining = deadline - monotonic()
                if remaining <= 0:
                    raise subprocess.TimeoutExpired(args, 2.5)
                return runner(
                    args,
                    **{
                        **kwargs,
                        "timeout": remaining,
                        "env": {**os.environ, "ATM_IDENTITY": req.caller},
                    },
                )

            reply = certify and certify(req, json.loads(raw), root, io)
            if reply is None:
                scoped = phase_bead(req, root, io)
                reply = (
                    handle(req, json.loads(raw), root, io, *scoped, hook)
                    if scoped
                    else Reply.not_applicable()
                )
        except BeadNotFound:
            reply = Reply.not_applicable()
        except Exception as error:
            reply = Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
    if isinstance(reply, Refusal):
        reply = Reply.refused(reply)
    return reply.to_json(hook)
