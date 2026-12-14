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
    print(f"PHASE_CONFIG_INVALID: {error}; run atm-bd install again", file=sys.stderr)
    print('{"result":"not-applicable"}')
