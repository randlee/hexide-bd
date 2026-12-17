"""Select the installed profile interpreter and execute a package entry point."""

import json
import os
from pathlib import Path
import runpy
import sys

TIMEOUT_MS = 2500
# Runs in the picked interpreter: atm_bd reads the phase profile before hexide loads (Rand 16 Dec).
ENTRY = """
import importlib, json, sys
from pathlib import Path
raw, module, doctor = sys.stdin.read(), sys.argv[1], False
fix = "Run `atm-bd install` again, then retry."
try:
    request = json.loads(raw)
    doctor = request.get("hook") == "doctor"
    from atm_bd import phase
    if not doctor:
        config = phase.load(Path.cwd(), str(request.get("phase")), allow_missing_phase_lead=True)
        plugin = getattr(config, "plugin", None)
        if not str(getattr(plugin, "profile", "")).startswith("hexide-bd"):
            raise SystemExit(print('{"result":"not-applicable"}'))
    if sys.argv[2:]:  # run by atm-bd's interpreter: hexide has none
        raise ImportError(sys.argv[2])
    print(importlib.import_module(module).run(raw))
except ValueError:
    print('{"result":"not-applicable"}')
except ImportError as error:
    reason = f"CACHE_UNAVAILABLE: {error}. {fix}"
    reply = {"result": "refused", "message": reason}
    print(json.dumps({"success": False, "message": reason, "findings": []} if doctor else reply))
"""


def launch(module, profile, fallback, args=()):
    # Replace this helper when atm-bd ships https://github.com/randlee/atm-bd/issues/416.
    try:
        selector = runpy.run_path(".claude/skills/atm-beads/scripts/profile-python.py")[
            "selected"
        ]
        python = str(selector(Path.cwd(), profile))
        hook = ["-c", ENTRY, module] if fallback == "hook" else ["-m", module, *args]
        os.execv(python, [python, *hook])
    except Exception as error:
        if fallback == "hook":  # atm-bd's recorded interpreter reads the profile
            try:
                atm = (Path.cwd() / ".atm-bd" / "python").read_text().strip()
                os.execv(
                    atm, [atm, "-c", ENTRY, module, f"select {profile} python: {error}"]
                )
            except OSError:
                pass
        if fallback == "review":
            raise SystemExit(
                f"PHASE_CONFIG_INVALID: select {profile} python: {error}; remedy: run `atm-bd install` from the environment that has atm-bd."
            )
        reason = f"CACHE_UNAVAILABLE: select {profile} python: {error}. Run `atm-bd install` again, then retry."
        if fallback == "cron":
            reason = f"PHASE_CONFIG_INVALID step=bootstrap: select {profile} python: {error}; run atm-bd install again"
            print(reason, file=sys.stderr)
        try:
            request = json.loads(sys.stdin.read() or "{}")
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
