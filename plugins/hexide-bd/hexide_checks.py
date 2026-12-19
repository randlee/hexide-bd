"""Task hooks check bd state matches the task step (Rand 18 Dec). One bd show each."""

from pathlib import Path

from atm_bd.bd import Bd
from atm_bd.models.route_contract import PhaseVars
from atm_bd_types import ErrorId as E, HookReply, Outcome, Refusal, same_agent
from pydantic import BaseModel



TIMEOUT = 2.0  # under ATM's 2.5 s hook limit


class Finding(BaseModel):
    id: str


class QaClose(PhaseVars):
    findings: list[Finding]


def doctor():
    return {"findings": []}


def _read(req, ids=()):
    """The one bd show: the task bead plus any finding ids."""
    try:
        beads = Bd(Path.cwd(), timeout=TIMEOUT).show([req.task_id, *ids])
    except Exception as error:
        return {}, Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
    beads = {bead["id"]: bead for bead in beads}
    return beads, None if req.task_id in beads else HookReply.not_applicable()


def _owner(req, bead, name, team):
    if same_agent(bead.get("assignee"), name or "", team, req.team):
        return HookReply.pass_through()
    agent = bead.get("assignee") or "unassigned"
    return Refusal(E.TASK_NOT_ASSIGNEE, bead=req.task_id, agent=agent)


def assign(req, vars):
    """Assignee is the target; bead open with every blocker closed."""
    beads, stop = _read(req)
    if stop:
        return stop
    bead = beads[req.task_id]
    blocked = any(
        dep.get("dependency_type") == "blocks" and dep.get("status") != "closed"
        for dep in bead.get("dependencies") or []
    )
    if bead.get("status") != "open" or blocked:
        return Refusal(E.BEAD_NOT_READY, bead=req.task_id, fix="assign only a bd ready bead")
    return _owner(req, bead, req.assignee, req.assignee_team or req.team)


def start(req, vars):
    """Assignee is the caller."""
    beads, stop = _read(req)
    return stop or _owner(req, beads[req.task_id], req.caller, req.caller_team)


def close(req, vars):
    """Completed: bead closed, findings poured. Refused or cancelled: bead open.

    Self-certified (Rand 17 Dec): no bd call; the text must name this task."""
    if vars.certify:
        if vars.certify.strip() == f"I certify bead {req.task_id} is closed":
            return HookReply.pass_through()
        return Refusal(E.REQUEST_INVALID, field="certify", fix=f"I certify bead {req.task_id} is closed")
    ids = [finding.id for finding in getattr(vars, "findings", [])]
    beads, stop = _read(req, ids)
    if stop:
        return stop
    status = beads[req.task_id].get("status")
    if req.outcome != Outcome.COMPLETED:
        if status == "open":
            return HookReply.pass_through()
        return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id, fix=f"bd update {req.task_id} --status open, then close again")
    if status != "closed":
        return Refusal(E.BEAD_NOT_CLOSED, bead=req.task_id, fix=f"bd close {req.task_id}, then close again")
    root = req.task_id.split(".")[0]
    missing = [i for i in ids if i not in beads or i.split(".")[0] != root or "stage:finding" not in (beads[i].get("labels") or [])]
    if missing:
        return Refusal(E.FINDINGS_NOT_POURED, ids=",".join(missing), sprint=req.task_id, fix="pour each finding under the phase root")
    return HookReply.pass_through()
