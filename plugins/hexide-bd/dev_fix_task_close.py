"""Dev/fix close: verify a fixed commit, then bead state and inbox."""

from atm_bd_types import ErrorId as E
from atm_bd_types import Refusal
from pydantic import ValidationError

from .hexide_close_common import close
from .hexide_hook_io import phase_config
from .hexide_models import DevClose


def verify_dev_evidence(variables, cwd, runner):
    if variables.fixed:
        result = runner(
            [
                "git",
                "rev-parse",
                "--verify",
                "--quiet",
                f"{variables.fixed}^{{commit}}",
            ],
            cwd=cwd,
            capture_output=True,
            text=True,
        )
        if result.returncode == 1:
            return Refusal(E.FIX_EVIDENCE, cause="fixed sha is absent")
        if result.returncode:
            raise RuntimeError(result.stderr or "git read failed")


def run(req, variables, beads):
    def verify(cwd, io):
        try:
            values = DevClose.model_validate(variables.model_dump())
        except ValidationError:
            return Refusal(E.FIX_EVIDENCE, cause="fixed, not_reproducible or declined")
        config = phase_config(cwd, variables.phase)
        return verify_dev_evidence(values, cwd / config.get("external_repo", "."), io)

    return close(req, variables, beads, verify)
