"""QA close: verify poured findings, then bead state and inbox."""

from atm_bd_types import ErrorId as E
from atm_bd_types import Refusal
from pydantic import ValidationError

from .hexide_close_common import close
from .hexide_hook_io import phase_config
from .hexide_models import QaClose


def verify_qa_findings(req, variables, records, root, open_only=False):
    missing = []
    for finding_id in variables.ids():
        record = records.get(finding_id)
        if (
            record is None
            or (open_only and record.status == "closed")
            or getattr(record, "parent", None) != root
            or "stage:finding" not in (record.labels or [])
        ):
            missing.append(finding_id)
    if missing:
        return Refusal(E.FINDINGS_NOT_POURED, ids=missing, sprint=req.task_id)


def run(req, variables, beads):
    def verify(cwd, io):
        try:
            values = QaClose.model_validate(variables.model_dump())
        except ValidationError:
            return Refusal(
                E.REQUEST_INVALID, field="findings", cause="findings[] of {id}"
            )
        if not variables.certify:
            audit = req.template_type() == "findings-audit-close"
            return verify_qa_findings(
                req,
                values,
                beads,
                phase_config(cwd, variables.phase).get("root"),
                open_only=audit,
            )

    return close(req, variables, beads, verify)
