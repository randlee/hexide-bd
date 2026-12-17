"""QA task.close (diagrams/qa-close.yaml; approved changes 16 Dec, PR #311/#313)."""

import tomllib

from atm_bd_types import ErrorId as E, Refusal

from .hexide_close_common import close as close_handle, template_values
from .hexide_hook_io import phase_file


def findings_shape(envelope):
    findings = template_values(envelope).get("findings")
    if not isinstance(findings, list) or not all(
        isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"]
        for f in findings
    ):
        return Refusal(E.REQUEST_INVALID, field="findings", cause="findings[] of {id}")


def verify_qa_findings(req, envelope, records, root, open_only=False):
    """Each finding is a stage:finding bead whose parent is the phase root (47ad53d)."""
    if (refusal := findings_shape(envelope)) is not None:
        return refusal
    missing = []
    for finding_id in finding_ids(envelope):
        record = records.get(finding_id, {})
        if open_only and record.get("status") == "closed":  # findings audit
            record = {}
        labels = record.get("labels") or []
        if record.get("parent") != root or "stage:finding" not in labels:
            missing.append(finding_id)
    if missing:
        return Refusal(E.FINDINGS_NOT_POURED, ids=missing, sprint=req.task_id)


def finding_ids(envelope):
    """Finding ids for the one `bd show <task> <f1>...` (hook-strategy rule 4)."""
    findings = template_values(envelope).get("findings")
    findings = findings if isinstance(findings, list) else []
    return [
        f["id"]
        for f in findings
        if isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"]
    ]


def handle(req, envelope, cwd, io, bead, name, shown):
    audit = "stage:findings-audit" in bead.get("labels", [])
    root = tomllib.loads(phase_file(cwd, name).read_text()).get("root")
    check = lambda: verify_qa_findings(req, envelope, shown, root, open_only=audit)  # noqa: E731
    return close_handle(req, envelope, cwd, io, bead, name, check)
