"""QA task.close (diagrams/qa-close.yaml, locked 7 Dec 2026)."""

import subprocess

from atm_bd_types import ErrorId as E, Refusal

if __package__:
    from .hexide_close_common import close
    from .hexide_hook_io import BeadNotFound, read
else:
    from hexide_close_common import close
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
    ids = [f["id"] for f in findings]
    try:  # one batched read: bd omits ids it cannot find, and fails only if none exist
        shown = (
            read("bd", "show", *ids, "--json", cwd=cwd, runner=runner) if ids else []
        )
    except BeadNotFound:
        shown = []
    records = {r["id"]: r for r in shown}
    missing = []
    for finding_id in ids:
        record = records.get(finding_id, {})
        if open_only and record.get("status") == "closed":  # findings audit
            record = {}
        if "stage:finding" not in record.get("labels", []):
            missing.append(finding_id)
    if missing:
        return Refusal(E.FINDINGS_NOT_POURED, ids=missing, sprint=req.task_id)


def handle(req, envelope, cwd, io, bead, name):
    def verify():
        audit = "stage:findings-audit" in bead.get("labels", [])
        return verify_qa_findings(req, envelope, cwd, io, open_only=audit)

    return close(req, envelope, cwd, io, bead, name, verify)
