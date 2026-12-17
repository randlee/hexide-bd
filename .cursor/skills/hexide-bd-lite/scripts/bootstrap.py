"""Select the installed profile interpreter and execute a package entry point."""

import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
import tomllib

TIMEOUT_MS = 2500


def hexide_request(raw):
    """Doctor, or a request whose phase file names a hexide-bd profile (no hexide import)."""
    try:
        request = json.loads(raw)
        if request.get("hook") == "doctor":
            return True
        name = Path(str(request["phase"])).name
        profile = tomllib.loads(Path(f".atm-bd/phase-{name}.toml").read_text())
        return profile["plugin"]["profile"].startswith("hexide-bd")
    except Exception:
        return False


def launch(module, profile, fallback, args=()):
    # Replace this helper when atm-bd ships https://github.com/randlee/atm-bd/issues/416.
    # Profile first: other profiles never load hexide (Rand 16 Dec).
    raw = sys.stdin.read() if fallback == "hook" else None
    if raw is not None:
        if not hexide_request(raw):
            print('{"result":"not-applicable"}')
            return
        replay = tempfile.TemporaryFile()
        replay.write(raw.encode())
        replay.seek(0)
        os.dup2(replay.fileno(), 0)
    try:
        selector = runpy.run_path(".claude/skills/atm-beads/scripts/profile-python.py")[
            "selected"
        ]
        python = str(selector(Path.cwd(), profile))
        os.execv(python, [python, "-m", module, *args])
    except Exception as error:
        if fallback == "review":
            raise SystemExit(
                f"PHASE_CONFIG_INVALID: select {profile} python: {error}; remedy: run `atm-bd install` from the environment that has atm-bd."
            )
        reason = f"CACHE_UNAVAILABLE: select {profile} python: {error}. Run `atm-bd install` again, then retry."
        if fallback == "cron":
            reason = f"PHASE_CONFIG_INVALID step=bootstrap: select {profile} python: {error}; run atm-bd install again"
            print(reason, file=sys.stderr)
        try:
            request = json.loads((sys.stdin.read() if raw is None else raw) or "{}")
        except (ValueError, TypeError):
            request = {}
        hook = request.get("hook") if isinstance(request, dict) else None
        if hook == "doctor":
            print(json.dumps({"success": False, "message": reason, "findings": []}))
        elif fallback == "cron":
            if hook == "cron.stop":
                print('{"stop": false}')
            else:
                sys.exit(1)
        else:  # hook-strategy rule 3: refuse, never warn
            print(json.dumps({"result": "refused", "message": reason}))
