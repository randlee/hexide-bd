"""Dev/fix task.close (diagrams/dev-fix-close.yaml, locked)."""

import subprocess
import tomllib

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import read
else:
    from hexide_hook_io import read


def verify_dev_evidence(req, envelope, cwd, runner=subprocess.run):
    source = envelope["request"]["message_source"].get("Template") or {}
    values = {**source.get("var_file_values", {}), **source.get("explicit_values", {})}
    evidence = values.get("evidence")
    if not (isinstance(evidence, dict) and len(evidence) == 1):
        return Refusal(E.FIX_EVIDENCE, cause="evidence {fixed} or {not_reproducible}")
    ((key, value),) = evidence.items()
    if (
        key not in ("fixed", "not_reproducible")
        or not isinstance(value, str)
        or not value
    ):
        return Refusal(E.FIX_EVIDENCE, cause="evidence {fixed} or {not_reproducible}")
    if key == "fixed":
        cmd = ["git", "rev-parse", "--verify", "--quiet", f"{value}^{{commit}}"]
        result = runner(cmd, cwd=cwd, capture_output=True, text=True, timeout=2)
        if result.returncode == 1:
            return Refusal(E.FIX_EVIDENCE, cause="fixed sha is absent")
        if result.returncode:
            raise RuntimeError(result.stderr or "git read failed")


def handle(req, envelope, cwd, io, bead, name):
    actions = [types.HookAction.close_original(req)]
    actions.append(types.HookAction.cron_trigger(name))
    outcome = envelope["request"]["task_op"]["outcome"]
    if outcome in ("refused", "cancelled"):
        claimed = bead.get("status") in ("in_progress", "hooked")
        if claimed and bead.get("assignee") == req.caller:
            return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id)
        return Reply.handled(actions)
    config = tomllib.loads((cwd / ".atm-bd" / f"phase-{name}.toml").read_text())
    refusal = verify_dev_evidence(
        req, envelope, cwd / config.get("external_repo", "."), io
    )
    if refusal is not None:
        return refusal
    if bead.get("status") != "closed" and bead.get("assignee") == req.caller:
        return Refusal(E.BEAD_NOT_CLOSED, bead=req.task_id)
    caller = f"{req.caller}@{envelope['team']}"
    counts = read("atm", "list", caller, "--json", "--limit", "1", cwd=cwd, runner=io)[
        "bucket_counts"
    ]
    unread, pending = counts["unread"], counts["pending_ack"]
    if unread != 0 or pending != 0:
        return Refusal(E.INBOX_NOT_CLEAR, unread=str(unread), pending_ack=str(pending))
    return Reply.handled(actions)
