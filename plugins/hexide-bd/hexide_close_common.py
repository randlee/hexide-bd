"""Shared close policy; each route supplies its evidence verifier."""

import tomllib

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import read
else:
    from hexide_hook_io import read


def template_values(envelope):
    source = envelope["request"]["message_source"].get("Template") or {}
    return {**source.get("var_file_values", {}), **source.get("explicit_values", {})}


def close_actions(req, name):
    return [types.HookAction.close_original(req), types.HookAction.cron_trigger(name)]


def report_close(req, envelope, cwd, io, bead, name):
    return Reply.handled(close_actions(req, name))


def handle(check, findings, req, envelope, cwd, io, bead, name):
    def verify():
        if findings:
            audit = "stage:findings-audit" in bead.get("labels", [])
            return check(req, envelope, cwd, io, open_only=audit)
        config = tomllib.loads((cwd / ".atm-bd" / f"phase-{name}.toml").read_text())
        return check(envelope, cwd / config.get("external_repo", "."), io)

    return close(req, envelope, cwd, io, bead, name, verify)


def close(req, envelope, cwd, io, bead, name, verify) -> Reply | Refusal:
    actions = close_actions(req, name)
    outcome = envelope["request"]["task_op"]["outcome"]
    if outcome in ("refused", "cancelled"):
        claimed = bead.get("status") in ("in_progress", "hooked")
        if claimed and bead.get("assignee") == req.caller:
            return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id)
        return Reply.handled(actions)
    refusal = verify()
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
