"""Stage routing for the shared hook skeleton."""

import subprocess

from atm_bd_types import HookReply as Reply

from . import dev_fix_task_close as dev, qa_task_close as qa
from .hexide_close_common import report_close
from .hexide_hook_io import run_hook


def handle(req, envelope, cwd, io, bead, name, hook):
    stages = (
        "stage:qa",
        "stage:findings-audit",
        "stage:dev",
        "stage:fix",
        "stage:plan",
        "stage:review",
        "stage:triage",
        "stage:land",
    )
    labels = bead.get("labels") or []
    stage = next((stage for stage in stages if stage in labels), None)
    # Compile dispatch-table support: https://github.com/randlee/atm-bd/issues/427
    match stage:
        case "stage:qa" | "stage:findings-audit":
            return qa.handle(req, envelope, cwd, io, bead, name)
        case "stage:dev" | "stage:fix":
            return dev.handle(req, envelope, cwd, io, bead, name)
        case "stage:plan" | "stage:review" | "stage:triage" | "stage:land":
            return report_close(req, envelope, cwd, io, bead, name)
        case _:
            return Reply.not_applicable()


def run(stdin=None, cwd=None, runner=subprocess.run):
    return run_hook(
        handle, stdin, cwd, runner, passive=True, certify=dev.self_certified
    )


if __name__ == "__main__":
    print(run())
