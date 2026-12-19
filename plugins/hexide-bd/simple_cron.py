"""Cron tick from diagrams/cron.yaml: close_parents -> bd ready -> assign_actions (Rand 09:35)."""

import json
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
    if values is None:
        worktrees = cron_collect.worktrees_by_branch(repo, deadline)
        values = lambda bead: worktree_values(
            bead, lookup=lambda branch: worktree_for(branch, worktrees=worktrees)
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
    """Cron's one job: assign bd ready beads to named agents with queue room (Rand 18 Dec)."""
    if envelope.get("hook") == "cron.stop":
        return {"stop": False}
    if (reply := answer_doctor(envelope)) is not None:
        return reply
    try:
        actions, _ = plan_assignments(
            envelope,
            Path.cwd(),
            envelope["phase"],
            time.monotonic() + BUDGET_S,
            profile,
            values,
        )
    except (
        Exception
    ) as error:  # skip this tick, never crash the team; the next tick retries
        print(f"cron skipped tick: {error!r}", file=sys.stderr)
        return {"result": "pass-through"}
    return (
        {"result": "handled", "atm-action": actions}
        if actions
        else {"result": "pass-through"}
    )


if __name__ == "__main__":
    envelope = json.load(sys.stdin)
    print(
        json.dumps(
            run(
                envelope, profile=sys.argv[1] if len(sys.argv) > 1 else "hexide-bd-lite"
            )
        )
    )
