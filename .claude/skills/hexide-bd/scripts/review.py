"""Run hexide_bd/review_impl.py under hexide-bd-lite's python, as atm-bd selects it.

atm-bd's profile-python.py picks the venv from the installed SKILL.md version (G7);
the implementation is found through that interpreter's hexide_bd package.
"""

import os
import runpy
import sys
from pathlib import Path

RUN = (
    "import os, runpy, sys, hexide_bd; "
    "p = os.path.join(os.path.dirname(hexide_bd.__file__), 'review_impl.py'); "
    "sys.argv[0] = p; sys.path.insert(0, os.path.dirname(p)); "
    "runpy.run_path(p, run_name='__main__')"
)

if __name__ == "__main__":
    selector = Path.cwd() / ".claude/skills/atm-beads/scripts/profile-python.py"
    try:
        interpreter = str(
            runpy.run_path(str(selector))["selected"](Path.cwd(), "hexide-bd-lite")
        )
    except Exception as error:  # noqa: BLE001 - any failure must name the remedy
        raise SystemExit(
            f"PHASE_CONFIG_INVALID: select hexide-bd-lite python: {error}; "
            "remedy: run `atm-bd install` from the environment that has atm-bd."
        )
    os.execv(interpreter, [interpreter, "-c", RUN, *sys.argv[1:]])
