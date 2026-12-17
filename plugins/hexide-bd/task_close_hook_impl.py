"""Stage routing for the shared hook skeleton."""

from functools import partial
import subprocess

from atm_bd_types import HookReply as Reply

from . import dev_fix_task_close as dev, qa_task_close as qa
from .hexide_close_common import certified, close_outcome, template_values
from .hexide_hook_io import run_hook


def handle(req, envelope, cwd, io, bead, name, shown):
    stages = ("stage:qa", "stage:findings-audit", "stage:dev", "stage:fix")
    labels = bead.get("labels") or []
    stage = next((stage for stage in stages if stage in labels), None)
    # Compile dispatch-table support: https://github.com/randlee/atm-bd/issues/427
    match stage:
        case "stage:qa" | "stage:findings-audit":
            return qa.handle(req, envelope, cwd, io, bead, name, shown)
        case "stage:dev" | "stage:fix":
            return dev.handle(req, envelope, cwd, io, bead, name, shown)
        case "stage:plan" | "stage:review" | "stage:triage" | "stage:land" | _:
            return (
                Reply.not_applicable()
            )  # report closes: no close diagram (Rand 16 Dec)


def certify(req, envelope, cwd, io):
    """No typed outcome: not-applicable. Self-certified: the vars choose the check."""
    if close_outcome(envelope) is None:
        return Reply.not_applicable()
    if "findings" in template_values(envelope):
        return certified(req, envelope, cwd, io, partial(qa.findings_shape, envelope))
    return certified(
        req, envelope, cwd, io, partial(dev.verify, envelope, cwd, io, req.phase)
    )


def run(stdin=None, cwd=None, runner=subprocess.run):
    return run_hook(handle, stdin, cwd, runner, certify=certify, extra=qa.finding_ids)


if __name__ == "__main__":
    print(run())
