"""Cron tick from diagrams/cron.yaml: close_parents -> bd ready -> assign_actions (Rand 09:35)."""

import json
from importlib.resources import files
import sys
import time
from pathlib import Path

from atm_bd import cron_collect
from atm_bd.bd import Bd
from atm_bd.hook_protocol import answer_doctor

from .hexide_worktree import ROOT, worktree_for

REFERENCES = (ROOT / "references").resolve()
TEMPLATES = REFERENCES.parent
BUDGET_S = 28  # one deadline for the whole tick


def worktree_values(bead, lookup=worktree_for):
    """Supply templates and resolve the bead's worktree when named."""
    branch = (bead.get("metadata") or {}).get("branch")
    return {
        "templates": str(REFERENCES),
        **({"worktree_path": lookup(branch)} if branch else {}),
    }


def plan_assignments(
    envelope, repo, phase, deadline, profile="hexide-bd-lite", values=None
):
    values = values or (
        lambda bead: worktree_values(
            bead, lookup=lambda branch: worktree_for(branch, repo, deadline=deadline)
        )
    )
    ready = Bd(repo, deadline=deadline).ready(phase)
    return cron_collect.assign_actions(
        envelope,
        ready,
        TEMPLATES,
        f"{profile}.cron",
        extra_values=values,
        deadline=deadline,
    )


def run(envelope, values=None, profile="hexide-bd-lite"):
    if (reply := answer_doctor(envelope)) is not None:
        return reply
    end = time.monotonic() + BUDGET_S
    step = "close"
    try:
        phase = envelope["phase"]
        root = (
            Path(str(files("hexide_bd_lite") / "assets"))
            if profile == "hexide-bd-lite"
            else Path(str(files("hexide_bd_swarm") / "assets"))
        )
        cron_collect.close_parents(phase, root, deadline=end)
        step = "assign"
        actions, skips = plan_assignments(
            envelope, Path.cwd(), phase, end, profile, values
        )
        for skip in skips:  # a skip, not a failure: the tick continues
            print(f"cron {skip['body']}", file=sys.stderr)
        if actions:
            return {"result": "handled", "atm-action": actions}
        return {"result": "pass-through"}
    # a failure ends the tick; ATM logs the failed run and the next tick retries
    except Exception as error:
        print(f"CRON_FAILED step={step}: {error!r}", file=sys.stderr)
        raise SystemExit(1) from error


if __name__ == "__main__":
    envelope = json.load(sys.stdin)
    stop = envelope.get("hook") == "cron.stop"
    print(
        json.dumps(
            {"stop": False}
            if stop
            else run(
                envelope, profile=sys.argv[1] if len(sys.argv) > 1 else "hexide-bd-lite"
            )
        )
    )
