"""Profile-owned child commands and task ownership."""

import json
import os
import subprocess
import tomllib
from pathlib import Path
from time import monotonic

# one budget per hook process: startup ~0.5 s + 1.4 s < ATM ~2.15 s (hxd-25dy)
DEADLINE = monotonic() + 1.4


def phase_config(cwd, name):
    return tomllib.loads((Path(cwd) / ".atm-bd" / f"phase-{name}.toml").read_text())


def commands(req):
    def run(args, **kwargs):
        remaining = DEADLINE - monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(args, 0)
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
    timeout = max(DEADLINE - monotonic(), 0.01)
    result = runner(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr or result.stdout)
    return json.loads(result.stdout)
