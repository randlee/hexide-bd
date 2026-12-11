"""Read hook inputs and distinguish a missing bead from an I/O failure."""

import json
import subprocess
import sys


class BeadNotFound(Exception):
    """The bd show command reported that the requested issue does not exist."""


def warn(stdin, refusal, hook):
    """Reply with the warning as a send to the caller, then the original command."""
    message = refusal.message(hook)
    try:
        envelope = json.loads(stdin)
        caller, team = envelope["caller"]["identity"], envelope["team"]
        original = envelope["request"]
    except (KeyError, TypeError, ValueError):
        return stderr(message)
    if not (caller and isinstance(caller, str) and team and isinstance(team, str)):
        return stderr(message)
    if not isinstance(original, dict):
        return stderr(message)
    to = {"agent": caller, "team": team}  # atm send::WriteRequest, as cron builds
    send = {**original, "to": to, "message_source": {"Inline": message}}
    send.update(task_id=None, task_op=None, requires_ack=False)
    actions = [{"command": "send", "request": send}]
    actions.append({"command": hook.as_str(), "request": original})
    return json.dumps({"result": "handled", "atm-action": actions})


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
