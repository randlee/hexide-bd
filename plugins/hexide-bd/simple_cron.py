"""Cron tick from diagrams/cron.yaml: close_parents -> bd ready -> assign_actions (Rand 09:35)."""

import json
import subprocess
import sys
import time
from pathlib import Path

from atm_bd import cron_collect

if __package__:
    from .hexide_worktree import worktree_for
else:
    from hexide_worktree import worktree_for

ROOT = Path(__file__).parent / "assets"
TEMPLATES = (ROOT / "references").resolve().parent  # real dir, in source or wheel
AUDIT = "hexide-bd-lite.cron"
BUDGET_S = 28  # one deadline for the whole tick, under CRON_TIMEOUT_MS = 30000


def command(*args, timeout):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{' '.join(args)}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def worktree_values(bead, lookup=worktree_for, *, cwd):
    """Supply the beads repository and resolve the bead's worktree when named."""
    branch = (bead.get("metadata") or {}).get("branch")
    return {
        # Remove when atm-bd supplies this: https://github.com/randlee/atm-bd/issues/324
        "beads_repo": str(cwd),
        "templates": str((ROOT / "references").resolve()),
        **({"worktree_path": lookup(branch)} if branch else {}),
    }


def run(envelope, read=None, values=None):
    end = time.monotonic() + BUDGET_S
    read = read or (lambda *a: command(*a, timeout=max(end - time.monotonic(), 0)))
    cwd = Path.cwd()
    values = values or (lambda bead: worktree_values(bead, cwd=cwd))
    step = "close"
    try:
        phase = envelope["phase"]
        cron_collect.close_parents(phase, ROOT, deadline=end)
        step = "ready"
        scope = ("-l", f"phase-{phase}", "--exclude-label", "anchor", "-n", "0")
        ready = read("bd", "ready", *scope, "--json")
        step = "assign"
        actions, skips = cron_collect.assign_actions(
            envelope, ready, TEMPLATES, AUDIT, values, deadline=end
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
    print(json.dumps({"stop": False} if stop else run(envelope)))
