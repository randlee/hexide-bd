"""Read hook inputs and distinguish a missing bead from an I/O failure."""

import json
import subprocess
import sys


class BeadNotFound(Exception):
    """The bd show command reported that the requested issue does not exist."""


def warn(stdin, refusal, hook):
    """Warn on stderr: ATM refuses a self-addressed send and rolls the command back."""
    return stderr(refusal.message(hook))


def stderr(message):
    """Warn on stderr only and let the original command run."""
    print(message, file=sys.stderr)
    return json.dumps({"result": "pass-through"})


def read(*args, cwd=None, runner=subprocess.run):
    result = runner(args, cwd=cwd, capture_output=True, text=True, timeout=2.5)
    if result.returncode:
        if (
            args[:2] == ("bd", "show")
            and "no issue" in (result.stderr + result.stdout).lower()
        ):
            raise BeadNotFound(args[-2])
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)
