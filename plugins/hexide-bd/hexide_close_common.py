"""Shared close policy; each route supplies its evidence verifier."""

import re

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

from .hexide_hook_io import read
from .hexide_names import same_agent


def template_values(envelope):
    source = envelope["request"]["message_source"].get("Template") or {}
    return {**source.get("var_file_values", {}), **source.get("explicit_values", {})}


def close_actions(req, name):
    return [types.HookAction.close_original(req), types.HookAction.cron_trigger(name)]


def inbox(envelope, cwd, io):
    address = f"{envelope['caller']['identity']}@{envelope['caller']['team']}"
    counts = read("atm", "list", address, "--json", "--limit", "1", cwd=cwd, runner=io)[
        "bucket_counts"
    ]
    unread, pending = counts["unread"], counts["pending_ack"]
    if unread != 0 or pending != 0:
        return Refusal(E.INBOX_NOT_CLEAR, unread=str(unread), pending_ack=str(pending))


def close(req, envelope, cwd, io, bead, name, verify) -> Reply | Refusal:
    who = envelope["caller"]

    def owns(assignee):
        return same_agent(assignee, who["identity"], who["team"], envelope["team"])

    actions = close_actions(req, name)
    if close_outcome(envelope) in ("refused", "cancelled"):
        claimed = bead.get("status") in ("in_progress", "hooked")
        if claimed and owns(bead.get("assignee")):
            return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id)
        return Reply.handled(actions)
    if (refusal := verify()) is not None:
        return refusal
    if bead.get("status") != "closed" and owns(bead.get("assignee")):
        return Refusal(E.BEAD_NOT_CLOSED, bead=req.task_id)
    return inbox(envelope, cwd, io) or Reply.handled(actions)


def close_outcome(envelope):
    """completed | refused | cancelled, else None (untyped: not-applicable)."""
    # Workaround: atm-bd's Python HookRequest has no outcome() (https://github.com/randlee/atm-bd/issues/454); remove when it lands.
    outcome = (envelope["request"].get("task_op") or {}).get("outcome")
    return outcome if outcome in ("completed", "refused", "cancelled") else None


def certified(req, envelope, cwd, io, verify):
    """A valid self_certify form skips bd; `verify` is the vars' own bd-free check."""
    # Workaround: atm-bd has no typed template vars (https://github.com/randlee/atm-bd/issues/450); remove when it lands.
    fields = tuple("bead bd_state commit pr reason at acknowledgement".split())
    values = template_values(envelope)
    form = {key: values.get(f"certify_{key}", "") for key in fields}
    if all(value == "" for value in form.values()):
        return None
    commit = form.get("commit") if isinstance(form, dict) else None
    if not (
        isinstance(form, dict)
        and form.get("bead") == req.task_id
        and form.get("bd_state") == "closed"
        and form.get("acknowledgement")
        == f"I certify {req.task_id} is complete at {form.get('commit')}"
        and re.fullmatch(r"[0-9a-f]{40}", str(form.get("commit")))
        and type(form.get("pr")) is int
        and all(isinstance(form.get(k), str) and form[k] for k in ("reason", "at"))
    ):
        remedy = f"fix the self_certify fields (acknowledgement: 'I certify {req.task_id} is complete at {commit}'), then close again"
        return Refusal(E.REQUEST_INVALID, field="self_certify", cause=remedy)
    refusal = verify() or inbox(envelope, cwd, io)
    return refusal or Reply.handled(close_actions(req, req.phase))
