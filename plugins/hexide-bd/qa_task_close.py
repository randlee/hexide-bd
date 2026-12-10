"""QA task.close (diagrams/qa-close.yaml, locked 7 Dec 2026)."""

import subprocess

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import BeadNotFound, read
else:
    from hexide_hook_io import BeadNotFound, read


def verify_qa_findings(req, envelope, cwd, runner=subprocess.run, open_only=False):
    source = envelope["request"]["message_source"].get("Template") or {}
    values = {**source.get("var_file_values", {}), **source.get("explicit_values", {})}
    findings = values.get("findings")
    if not isinstance(findings, list) or not all(
        isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"]
        for f in findings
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
        if open_only:  # findings audit: existing findings that are not closed
            parent = bool(record) and record.get("status") != "closed"
        if not parent or "stage:finding" not in record.get("labels", []):
            missing.append(finding_id)
    if missing:
        return Refusal(E.FINDINGS_NOT_POURED, ids=missing, sprint=req.task_id)


def handle(req, envelope, cwd, io, bead, name):
    actions = [types.HookAction.close_original(req)]
    actions.append(types.HookAction.cron_trigger(name))
    outcome = envelope["request"]["task_op"]["outcome"]
    if outcome in ("refused", "cancelled"):
        claimed = bead.get("status") in ("in_progress", "hooked")
        if claimed and bead.get("assignee") == req.caller:
            return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id)
        return Reply.handled(actions)
    audit = "stage:findings-audit" in bead.get("labels", [])
    refusal = verify_qa_findings(req, envelope, cwd, io, open_only=audit)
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
