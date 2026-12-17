"""Dev/fix task.close (diagrams/dev-fix-close.yaml, locked)."""

import re
import subprocess
import tomllib

from atm_bd_types import ErrorId as E, HookReply as Reply, Refusal

from .hexide_close_common import close as close_handle, close_actions, inbox
from .hexide_close_common import template_values
from .hexide_names import same_agent


def verify_dev_evidence(envelope, cwd, runner=subprocess.run):
    values = template_values(envelope)
    evidence = {
        k: values[k] for k in ("fixed", "not_reproducible", "declined") if k in values
    }
    if len(evidence) != 1 or not all(
        isinstance(v, str) and v for v in evidence.values()
    ):
        return Refusal(E.FIX_EVIDENCE, cause="fixed, not_reproducible or declined")
    ((key, value),) = evidence.items()
    if key == "fixed":
        cmd = ["git", "rev-parse", "--verify", "--quiet", f"{value}^{{commit}}"]
        result = runner(cmd, cwd=cwd, capture_output=True, text=True, timeout=2)
        if result.returncode == 1:
            return Refusal(E.FIX_EVIDENCE, cause="fixed sha is absent")
        if result.returncode:
            raise RuntimeError(result.stderr or "git read failed")


def verify(envelope, cwd, io, name):
    config = tomllib.loads((cwd / ".atm-bd" / f"phase-{name}.toml").read_text())
    return verify_dev_evidence(envelope, cwd / config.get("external_repo", "."), io)


def handle(req, envelope, cwd, io, bead, name):
    who = envelope["caller"]

    def owns(assignee):
        return same_agent(assignee, who["identity"], who["team"], envelope["team"])

    address = f"{who['identity']}@{who['team']}"
    check = lambda: verify(envelope, cwd, io, name)  # noqa: E731
    return close_handle(req, envelope, cwd, io, bead, name, check, owns, address)


def self_certified(req, envelope, cwd, io):
    """A valid self_certify form closes without bd (after ATM_HOOK_TIMEOUT)."""
    # Workaround: atm-bd has no typed template vars (https://github.com/randlee/atm-bd/issues/450); remove when it lands.
    form = template_values(envelope).get("self_certify")
    if not form:
        return None
    if not (
        isinstance(form, dict)
        and form.get("bead") == req.task_id
        and form.get("bd_state") == "closed"
        and re.fullmatch(r"[0-9a-f]{40}", str(form.get("commit")))
        and type(form.get("pr")) is int
        and all(isinstance(form.get(k), str) and form[k] for k in ("reason", "at"))
    ):
        remedy = "fix the self_certify fields, then close again"
        return Refusal(E.REQUEST_INVALID, field="self_certify", cause=remedy)
    who = envelope["caller"]
    return (
        verify(envelope, cwd, io, req.phase)
        or inbox(f"{who['identity']}@{who['team']}", cwd, io)
        or Reply.handled(close_actions(req, req.phase))
    )
