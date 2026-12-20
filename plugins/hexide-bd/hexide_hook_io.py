"""Profile-owned child commands and task ownership."""

import json
import os
import subprocess
import tomllib
from pathlib import Path
from time import monotonic

TIMEOUT = 1.2  # startup ~0.5 s + 1.2 s replies inside ATM's ~2.15 s request deadline (hxd-25dy)


def phase_config(cwd, name):
    return tomllib.loads((Path(cwd) / ".atm-bd" / f"phase-{name}.toml").read_text())


def commands(req):
    deadline = monotonic() + TIMEOUT

    def run(args, **kwargs):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(args, TIMEOUT)
        return subprocess.run(
            args,
            check=kwargs.pop("check", False),
            **{
                **kwargs,
                "timeout": remaining,
                "env": {**os.environ, "ATM_IDENTITY": req.caller},
            },
        )

    return run


def read(*args, cwd=None, runner=subprocess.run):
    result = runner(args, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)
