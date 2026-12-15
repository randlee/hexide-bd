import json
import os
import runpy
from pathlib import Path
import sys

TIMEOUT_MS = 2500
profile = Path(__file__).resolve().parents[1].name
try:
    # atm-bd selects the venv from this profile's installed SKILL.md version (G7).
    selector = runpy.run_path(".claude/skills/atm-beads/scripts/profile-python.py")[
        "selected"
    ]
    python = str(selector(Path.cwd(), profile))
    os.execv(python, [python, "-m", "hexide_bd.task_start_hook_impl", "task.assign"])
except Exception as error:  # noqa: BLE001 - any failure must reply
    reason = f"PHASE_CONFIG_INVALID: {error}; run atm-bd install again"
    print(reason, file=sys.stderr)
    try:
        request = json.loads(sys.stdin.read() or "{}")
    except (ValueError, TypeError):
        request = {}
    if isinstance(request, dict) and request.get("hook") == "doctor":
        print(json.dumps({"success": False, "message": reason, "findings": []}))
    else:
        print('{"result":"not-applicable"}')
