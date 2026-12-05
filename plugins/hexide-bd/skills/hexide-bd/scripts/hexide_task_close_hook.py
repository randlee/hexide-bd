"""Hexide-owned close flow; SSOT: diagrams/dev-fix-close.yaml. Copied from atm_bd."""

import sys
from pathlib import Path
import atm_bd_types as types
from atm_bd_types import ErrorId as E, Hook, HookAction, Refusal, Stage, Status
from atm_bd_types import HookReply as Reply
from atm_bd import git, phase
from atm_bd.beads import BdCli

TIMEOUT_MS = 2500


def handle(req, policy, cwd, reader, config_loader=types.load_phase_config):
    paths = sorted((cwd / ".atm-bd").glob("phase-*.toml"))
    if not paths:
        return Reply.not_applicable()
    bead = reader.show(req.task_id)
    if isinstance(bead, Refusal):
        if bead.id == E.BEAD_NOT_FOUND:
            return Reply.not_applicable()
        return Reply.refused(bead)
    configs = {p.stem[6:]: config_loader(str(p)) for p in paths}
    valid = {k: v for k, v in configs.items() if not isinstance(v, Refusal)}
    for path in paths:
        error = configs[path.stem[6:]]
        if (
            isinstance(error, Refusal)
            and bead.phase
            and phase.root_hint(path) == bead.phase
        ):
            return Reply.refused(error)
    name = phase.task_phase(bead, req, valid)
    config = configs.get(name)
    if isinstance(config, Refusal):
        return Reply.refused(config)
    if config is None or bead.stage not in (Stage.DEV, Stage.FIX):
        return Reply.not_applicable()
    transition = types.CloseTransition.select(req, bead)
    if isinstance(transition, Refusal):
        return Reply.refused(transition)
    if transition == types.CloseTransition.GIVE_BACK:
        if (
            bead.status in (Status.IN_PROGRESS, Status.HOOKED)
            and bead.assignee == req.caller
        ):
            return Reply.refused(Refusal(E.BEAD_STILL_CLAIMED, bead=bead.id))
        return Reply.pass_through()
    if transition != types.CloseTransition.WORK_CLOSE:
        return Reply.not_applicable()
    evidence = req.fix_evidence()
    if isinstance(evidence, Refusal):
        return Reply.refused(evidence)
    if evidence.sha:
        exists = git.sha_exists(phase.main_repo(config, cwd), evidence.sha, req.phase)
        if isinstance(exists, Refusal):
            return Reply.refused(exists)
        if not exists:
            return Reply.refused(Refusal(E.FIX_EVIDENCE, cause="fixed sha is absent"))
    refusal = policy.verify_dev_evidence(req, bead) if policy else None
    if refusal is not None:
        return Reply.refused(refusal)
    if bead.status != Status.CLOSED:
        return Reply.refused(Refusal(E.BEAD_NOT_CLOSED, bead=bead.id))
    inbox = reader.inbox_counts(req.caller)
    if isinstance(inbox, Refusal):
        return Reply.refused(inbox)
    if inbox != (0, 0):
        return Reply.refused(
            Refusal(E.INBOX_NOT_CLEAR, unread=str(inbox[0]), pending_ack=str(inbox[1]))
        )
    return Reply.handled(
        [HookAction.close_original(req), HookAction.cron_trigger(name)]
    )


def run(policy=None, stdin=None, cwd=None, reader=None):
    try:
        req = types.HookRequest.parse(sys.stdin.read() if stdin is None else stdin)
    except Exception as error:
        req = Refusal(E.REQUEST_INVALID, field="request", cause=str(error))
    if isinstance(req, Refusal):
        return Reply.refused(req).to_json(Hook.TASK_CLOSE)
    cwd = (cwd or Path.cwd()).resolve()
    try:
        reply = handle(req, policy, cwd, reader or BdCli(cwd, req.phase))
    except Exception as error:
        reply = Reply.refused(
            Refusal(E.CACHE_UNAVAILABLE, phase=req.phase, reason=str(error))
        )
    return reply.to_json(Hook.TASK_CLOSE)


if __name__ == "__main__":
    print(run())
