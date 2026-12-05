"""Read hook inputs and distinguish a missing bead from an I/O failure."""

import json
import subprocess
import sys


class BeadNotFound(Exception):
    """The bd show command reported that the requested issue does not exist."""


def warn(stdin, refusal, hook, cwd, runner):
    """Deliver the typed warning without blocking the original command."""
    message = refusal.message(hook)
    try:
        envelope = json.loads(stdin)
        caller = envelope["caller"]["identity"]
        team = envelope["team"]
        if (
            not isinstance(caller, str)
            or not caller
            or not isinstance(team, str)
            or not team
        ):
            raise ValueError("caller unavailable")
        result = runner(
            ("atm", "send", f"{caller}@{team}", message),
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=1,
        )
        if result.returncode:
            raise RuntimeError(result.stderr or result.stdout)
    except Exception:
        print(message, file=sys.stderr)


def read(*args, cwd=None, runner=subprocess.run):
    result = runner(args, cwd=cwd, capture_output=True, text=True, timeout=1)
    if result.returncode:
        if (
            args[:2] == ("bd", "show")
            and "no issue" in (result.stderr + result.stdout).lower()
        ):
            raise BeadNotFound(args[-2])
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)
