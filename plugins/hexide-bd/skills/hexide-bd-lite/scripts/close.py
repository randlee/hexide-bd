"""Stage dispatch copied from task_close_hook_impl.handle at 8dffd80."""

from atm_bd_types import HookReply as Reply

from hexide_bd import dev_fix_task_close as dev, qa_task_close as qa


# Workaround: https://github.com/randlee/atm-bd/issues/497
# Remove this adapter when the fixing router release lands.
def run(req, variables, beads):
    if variables.certify:
        if req.template_type() == "report-close":
            return Reply.not_applicable()
        if "findings" in req.template_vars():
            return qa.run(req, variables, beads)
        return dev.run(req, variables, beads)
    stages = ("stage:qa", "stage:findings-audit", "stage:dev", "stage:fix")
    labels = beads[req.task_id].labels or []
    stage = next((stage for stage in stages if stage in labels), None)
    match stage:
        case "stage:qa" | "stage:findings-audit":
            return qa.run(req, variables, beads)
        case "stage:dev" | "stage:fix":
            return dev.run(req, variables, beads)
        case "stage:plan" | "stage:review" | "stage:triage" | "stage:land" | _:
            return Reply.not_applicable()
