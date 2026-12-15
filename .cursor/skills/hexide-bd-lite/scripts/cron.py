import json
import os
import runpy
from pathlib import Path
import sys

TIMEOUT_MS = 2500
CRON_TIMEOUT_MS = 30000

profile = Path(__file__).resolve().parents[1].name
try:
    # atm-bd selects the venv from this profile's installed SKILL.md version (G7).
    selector = runpy.run_path(".claude/skills/atm-beads/scripts/profile-python.py")[
        "selected"
    ]
    python = str(selector(Path.cwd(), profile))
    os.execv(python, [python, "-m", "hexide_bd.simple_cron"])
except Exception as error:  # noqa: BLE001 - any failure must reply
    reason = f"select {profile} python: {error}; run atm-bd install again"
    print(f"PHASE_CONFIG_INVALID step=bootstrap: {reason}", file=sys.stderr)
    request = json.loads(sys.stdin.read() or "{}")
    if request.get("hook") == "doctor":
        print(json.dumps({"success": False, "message": reason, "findings": []}))
    elif request.get("hook") != "cron.stop":
        sys.exit(1)  # a failed tick: ATM logs the run, no silent pass-through
    else:
        print('{"stop": false}')
