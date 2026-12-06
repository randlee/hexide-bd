"""Launch the installed Hexide task hook with the recorded interpreter."""

import os
import sys
from pathlib import Path

TIMEOUT_MS = 2500

if __name__ == "__main__":
    try:
        interpreter = (Path.cwd() / ".atm-bd" / "python").read_text().strip()
        if not interpreter or not Path(interpreter).is_absolute():
            raise ValueError("recorded interpreter must be an absolute path")
        os.execv(
            interpreter, [interpreter, "-m", "hexide_bd.task_start_hook", *sys.argv[1:]]
        )
    except (OSError, ValueError) as error:
        print(
            f"PHASE_CONFIG_INVALID: {error}; run atm-bd install again", file=sys.stderr
        )
        print('{"result":"not-applicable"}')
