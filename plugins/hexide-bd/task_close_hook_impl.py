"""Stage routing for the shared hook skeleton."""

import subprocess

from atm_bd_types import HookReply as Reply

if __package__:
    from . import dev_fix_task_close as dev, qa_task_close as qa
    from .hexide_close_common import report_close
    from .hexide_hook_io import run_hook
else:
    import dev_fix_task_close as dev
    import qa_task_close as qa
    from hexide_close_common import report_close
    from hexide_hook_io import run_hook


def handle(req, envelope, cwd, io, bead, name, hook):
    routes = {
        "stage:qa": qa.handle,
        "stage:findings-audit": qa.handle,
        "stage:dev": dev.handle,
        "stage:fix": dev.handle,
        "stage:plan": report_close,
        "stage:review": report_close,
        "stage:triage": report_close,
        "stage:land": report_close,
    }
    labels = bead.get("labels") or []
    route = next((route for stage, route in routes.items() if stage in labels), None)
    return (
        route(req, envelope, cwd, io, bead, name) if route else Reply.not_applicable()
    )


def run(stdin=None, cwd=None, runner=subprocess.run):
    return run_hook(handle, stdin, cwd, runner)


if __name__ == "__main__":
    print(run())
