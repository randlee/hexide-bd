"""Owned close flow (diagrams/dev-fix-close.yaml); copied from atm-bd 4385714."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

import atm_bd_types as types
from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

if __package__:
    from .hexide_hook_io import BeadNotFound, read, warn
    from .hexide_identity import caller_identity
else:
    from hexide_hook_io import BeadNotFound, read, warn
    from hexide_identity import caller_identity

TIMEOUT_MS = 2500


def verify_dev_evidence(evidence, repo, runner):
    if evidence.sha:
        cmd = ["git", "rev-parse", "--verify", "--quiet", f"{evidence.sha}^{{commit}}"]
        result = runner(cmd, cwd=repo, capture_output=True, text=True, timeout=2)
        if result.returncode == 1:
            return Refusal(E.FIX_EVIDENCE, cause="fixed sha is absent")
        if result.returncode:
            raise RuntimeError(result.stderr or "git read failed")
    return None


def handle(req, envelope, cwd, io=subprocess.run):
    bead = read("bd", "show", req.task_id, "--json", cwd=cwd, runner=io)[0]
    name = (bead.get("metadata") or {}).get("phase")
    if name != req.phase or not isinstance(name, str) or Path(name).name != name:
        return Reply.not_applicable()
    path = cwd / ".atm-bd" / f"phase-{name}.toml"
    if not path.is_file() or not {"stage:dev", "stage:fix"}.intersection(
        bead.get("labels") or []
    ):
        return Reply.not_applicable()
    config = tomllib.loads(path.read_text())
    outcome = envelope["request"]["task_op"]["outcome"]
    if outcome in ("refused", "cancelled"):
        claimed = bead.get("status") in ("in_progress", "hooked")
        if claimed and bead.get("assignee") == req.caller:
            return Refusal(E.BEAD_STILL_CLAIMED, bead=req.task_id)
        return Reply.pass_through()
    evidence = req.fix_evidence()
    if isinstance(evidence, Refusal):
        return evidence
    refusal = verify_dev_evidence(evidence, cwd / config.get("external_repo", "."), io)
    if refusal is not None:
        return refusal
    if bead.get("status") != "closed":
        return Refusal(E.BEAD_NOT_CLOSED, bead=req.task_id)
    caller = f"{req.caller}@{envelope['team']}"
    counts = [
        read("atm", "list", caller, selector, "--json", cwd=cwd, runner=io)["count"]
        for selector in ("--unread", "--pending-ack")
    ]
    if counts != [0, 0]:
        context = dict(unread=str(counts[0]), pending_ack=str(counts[1]))
        return Refusal(E.INBOX_NOT_CLEAR, **context)
    return Reply.handled(
        [types.HookAction.close_original(req), types.HookAction.cron_trigger(name)]
    )


def run(stdin=None, cwd=None, runner=subprocess.run):
    try:
        stdin = sys.stdin.read() if stdin is None else stdin
        req = types.HookRequest.parse(stdin)
        if isinstance(req, Refusal):
            warn(stdin, req, types.Hook.TASK_CLOSE, cwd or Path.cwd(), runner)
            return Reply.pass_through().to_json(types.Hook.TASK_CLOSE)
    except Exception as error:
        failure = Refusal(E.REQUEST_INVALID, field="request", cause=str(error))
        warn(stdin, failure, types.Hook.TASK_CLOSE, cwd or Path.cwd(), runner)
        return Reply.pass_through().to_json(types.Hook.TASK_CLOSE)
    try:
        root = (cwd or Path.cwd()).resolve()
        with caller_identity(req.caller):
            reply = handle(req, json.loads(stdin), root, runner)
            if isinstance(reply, Refusal):
                warn(stdin, reply, types.Hook.TASK_CLOSE, root, runner)
                reply = Reply.pass_through()
    except BeadNotFound:
        reply = Reply.not_applicable()
    except Exception as error:
        failure = Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
        with caller_identity(req.caller):
            warn(stdin, failure, types.Hook.TASK_CLOSE, cwd or Path.cwd(), runner)
        reply = Reply.pass_through()
    return reply.to_json(types.Hook.TASK_CLOSE)


if __name__ == "__main__":
    print(run())
