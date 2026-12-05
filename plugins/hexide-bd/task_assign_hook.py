"""Python 3.8-compatible ATM launcher for the Hexide implementation."""

from pathlib import Path
from runpy import run_path

TIMEOUT_MS = 2500

if __name__ == "__main__":
    launch = run_path(str(Path(__file__).with_name("atm_bd_bootstrap.py")))["launch"]
    launch("task_assign_hook_impl.py", hook=True)
