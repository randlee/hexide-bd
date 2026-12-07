"""QA close flow (diagrams/qa-close.yaml), pending design approval."""

import json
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

TIMEOUT_MS = 2500


def verify_qa_findings(req, envelope, cwd, runner=subprocess.run):
    source = envelope["request"]["message_source"].get("Template") or {}
    values = {**source.get("var_file_values", {}), **source.get("explicit_values", {})}
    findings = values.get("findings")
    if not isinstance(findings, list) or not all(
        isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"] for f in findings
    ):
        return Refusal(E.REQUEST_INVALID, field="findings", cause="findings[] of {id}")
    missing = []
    for finding_id in (f["id"] for f in findings):
        try:
            record = read("bd", "show", finding_id, "--json", cwd=cwd, runner=runner)[0]
        except BeadNotFound:
            record = {}
        parent = any(
            d.get("type") == "parent-child" and d.get("depends_on_id") == req.task_id
            for d in record.get("dependencies", [])
        )
        if not parent or "stage:finding" not in record.get("labels", []):
            missing.append(finding_id)
    if missing:
        return Refusal(E.FINDINGS_NOT_POURED, ids=missing, sprint=req.task_id)


def handle(req, envelope, cwd, io=subprocess.run, bead=None):
    bead = bead or read("bd", "show", req.task_id, "--json", cwd=cwd, runner=io)[0]
    name = (bead.get("metadata") or {}).get("phase")
    if name != req.phase or not isinstance(name, str) or Path(name).name != name:
        return Reply.not_applicable()
    path = cwd / ".atm-bd" / f"phase-{name}.toml"
    if not path.is_file() or not {"stage:qa"}.intersection(bead.get("labels") or []):
        return Reply.not_applicable()
    actions = [types.HookAction.close_original(req)]
    actions.append(types.HookAction.cron_trigger(name))
    outcome = envelope["request"]["task_op"]["outcome"]
    if outcome in ("refused", "cancelled"):
        claimed = bead.get("status") in ("in_progress", "hooked")
        if claimed and bead.get("assignee") == req.caller:
            return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id)
        return Reply.handled(actions)
    refusal = verify_qa_findings(req, envelope, cwd, io)
    if refusal is not None:
        return refusal
    if bead.get("status") != "closed" and bead.get("assignee") == req.caller:
        return Refusal(E.BEAD_NOT_CLOSED, bead=req.task_id)
    caller = f"{req.caller}@{envelope['team']}"
    counts = read("atm", "list", caller, "--json", "--limit", "1", cwd=cwd, runner=io)[
        "bucket_counts"
    ]
    unread, pending = counts["unread"], counts["pending_ack"]
    if unread != 0 or pending != 0:
        return Refusal(E.INBOX_NOT_CLEAR, unread=str(unread), pending_ack=str(pending))
    return Reply.handled(actions)


def run(stdin=None, cwd=None, runner=subprocess.run):
    try:
        stdin = sys.stdin.read() if stdin is None else stdin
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
