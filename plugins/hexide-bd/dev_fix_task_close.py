"""Dev/fix task.close (diagrams/dev-fix-close.yaml, locked)."""

import subprocess
import tomllib

from atm_bd_types import ErrorId as E, Refusal

from .hexide_close_common import close as close_handle, template_values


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


def handle(req, envelope, cwd, io, bead, name):
    def verify():
        config = tomllib.loads((cwd / ".atm-bd" / f"phase-{name}.toml").read_text())
        return verify_dev_evidence(envelope, cwd / config.get("external_repo", "."), io)

    return close_handle(req, envelope, cwd, io, bead, name, verify)
