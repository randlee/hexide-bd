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


# The one task-hook deadline (ATM kills a task hook at 2.5 s). Launchers keep their own
# TIMEOUT_MS = 2500 literal: atm-bd install reads it from each launcher script's text.
TIMEOUT = 2.5


class BeadNotFound(Exception):
    """The bd show command reported that the requested issue does not exist."""


def show(ids, cwd, runner):
    # Bd.ids omits hooked/pinned until fixed: https://github.com/randlee/atm-bd/issues/448
    try:
        return Bd(
            cwd, timeout=TIMEOUT, runner=lambda args, **kw: runner(tuple(args), **kw)
        ).show(ids)
    except BdError as error:
        # Typed missing IDs are absent: https://github.com/randlee/atm-bd/issues/414
        if "no issue" in str(error.__cause__).lower():
            raise BeadNotFound(ids[-1]) from error
        raise RuntimeError(str(error.__cause__)) from error


def read(*args, cwd=None, runner=subprocess.run):
    result = runner(args, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)


def phase_file(cwd, name):
    """The `.atm-bd/phase-<name>.toml` path; any directory part of name is dropped."""
    return Path(cwd).resolve() / ".atm-bd" / f"phase-{Path(str(name)).name}.toml"


def phase_config(cwd, name):
    return tomllib.loads(phase_file(cwd, name).read_text())


def phase_bead(req, cwd, io, extra=()):
    """One `bd show` of the task plus `extra` ids; None outside this phase."""
    shown = {r["id"]: r for r in show([req.task_id, *extra], cwd, io)}
    bead = shown.get(req.task_id) or {}
    name = (bead.get("metadata") or {}).get("phase")
    if name != req.phase or not isinstance(name, str) or Path(name).name != name:
        return None
    return (bead, name, shown) if phase_file(cwd, name).is_file() else None


def owned(req, bead, same):
    """Shared by task.start and task.assign; a change here changes both.

    Stage-labelled bead: pass-through for its assignee, else TASK_NOT_ASSIGNEE."""
    if not any(label.startswith("stage:") for label in bead.get("labels") or []):
        return Reply.not_applicable()
    if same:
        return Reply.pass_through()
    agent = bead.get("assignee") or "unassigned"
    return Refusal(E.TASK_NOT_ASSIGNEE, bead=req.task_id, agent=agent)


def hexide_phase(envelope, cwd):
    """The request phase's registered file names a hexide-bd profile."""
    profile = phase_config(cwd, envelope["phase"])["plugin"]["profile"]
    return profile.startswith("hexide-bd")


def run_hook(
    handle,
    stdin=None,
    cwd=None,
    runner=subprocess.run,
    hook=types.Hook.TASK_CLOSE,
    certify=None,
    extra=lambda envelope: (),
):
    deadline = monotonic() + TIMEOUT
    root = (cwd or Path.cwd()).resolve()
    strict, envelope = False, {}
    try:
        raw = sys.stdin.read() if stdin is None else stdin
        if (reply := answer_doctor(raw)) is not None:
            return json.dumps(reply)
        envelope = json.loads(raw)
        if not hexide_phase(envelope, root):
            return Reply.not_applicable().to_json(hook)
        strict = hook == types.Hook.TASK_CLOSE and bool(
            (envelope.get("request") or {}).get("task_op")
        )
        req = types.HookRequest.parse(raw)
    except Exception as error:
        req = Refusal(E.REQUEST_INVALID, field="request", cause=str(error))
    if isinstance(req, Refusal):
        reply = Reply.refused(req) if strict else Reply.not_applicable()
        return reply.to_json(hook)
    try:

        def io(args, **kwargs):
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(args, TIMEOUT)
            return runner(
                args,
                **{
                    **kwargs,
                    "timeout": remaining,
                    "env": {**os.environ, "ATM_IDENTITY": req.caller},
                },
            )

        reply = certify and certify(req, envelope, root, io)
        if reply is None:
            scoped = phase_bead(req, root, io, extra(envelope))
            reply = (
                handle(req, envelope, root, io, *scoped)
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
