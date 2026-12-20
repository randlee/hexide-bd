"""Task hooks check bd state matches the task step (Rand 18 Dec). One bd show each."""

from pathlib import Path

from atm_bd.bd import Bd
from atm_bd.models.beads import Bead
from atm_bd_types import ErrorId as E
from atm_bd_types import HookReply, Outcome, Refusal, same_agent

from . import dev_fix_task_close as dev
from . import qa_task_close as qa
from .hexide_close_common import refused
from .hexide_hook_io import DEADLINE
from .hexide_models import Finding, QaClose  # noqa: F401 - public route model


def doctor():
    return {"findings": []}


def _read(req, ids=()):
    """The one bd show: the task bead plus any finding ids."""
    try:
        beads = Bd(Path.cwd(), deadline=DEADLINE).show([req.task_id, *ids])
    except Exception as error:
        return {}, Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
    beads = {bead["id"]: bead for bead in beads}
    bead = beads.get(req.task_id, {})
    applies = (bead.get("metadata") or {}).get("phase", req.phase) == req.phase and any(
        label.startswith("stage:") for label in bead.get("labels") or []
    )
    return beads, None if applies else HookReply.not_applicable()


def _owner(req, bead, name, team):
    if same_agent(bead.get("assignee"), name or "", team, req.team):
        return HookReply.pass_through()
    agent = bead.get("assignee") or "unassigned"
    return Refusal(E.TASK_NOT_ASSIGNEE, bead=req.task_id, agent=agent)


def assign(req, vars):
    """Assignee is the target; bead open with every blocker closed."""
    beads, stop = _read(req)
    if isinstance(stop, Refusal) and stop.id == E.CACHE_UNAVAILABLE:
        return HookReply.pass_through()
    if stop:
        return stop
    bead = beads[req.task_id]
    blocked = any(
        dep.get("dependency_type") == "blocks" and dep.get("status") != "closed"
        for dep in bead.get("dependencies") or []
    )
    if bead.get("status") != "open" or blocked:
        return Refusal(
            E.BEAD_NOT_READY,
            bead=req.task_id,
            status="blocked"
            if bead.get("status") == "open"
            else str(bead.get("status", "")),
            fix="assign only a bd ready bead",
        )
    return _owner(req, bead, req.assignee, req.assignee_team or req.team)


def start(req, vars):
    """Assignee is the caller."""
    beads, stop = _read(req)
    if isinstance(stop, Refusal) and stop.id == E.CACHE_UNAVAILABLE:
        return HookReply.pass_through()
    return stop or _owner(req, beads[req.task_id], req.caller, req.caller_team)


def close(req, vars):
    """Native typed route; df3896d profile decisions consume the one bead read."""
    kind = req.template_type()
    if kind == "report-close":
        return HookReply.not_applicable()
    if vars.certify and req.outcome == Outcome.COMPLETED:
        if vars.certify != f"I certify bead {req.task_id} is closed":
            return Refusal(
                E.REQUEST_INVALID,
                field="certify",
                fix=f"I certify bead {req.task_id} is closed",
            )
        beads = {}
    else:
        ids = [finding.id for finding in getattr(vars, "findings", [])]
        records, stop = _read(req, ids)
        if stop:
            return stop
        if req.outcome == Outcome.COMPLETED and not set(
            records[req.task_id].get("labels") or []
        ).intersection(("stage:dev", "stage:fix", "stage:qa", "stage:findings-audit")):
            return HookReply.not_applicable()
        beads = {key: Bead.model_validate(record) for key, record in records.items()}
    if req.outcome != Outcome.COMPLETED:
        return refused(req, vars, beads)
    return (qa if kind in ("qa-close", "findings-audit-close") else dev).run(
        req, vars, beads
    )
