"""Python 3.8-compatible ATM launcher for the Hexide implementation."""

from pathlib import Path
from runpy import run_path

CRON_TIMEOUT_MS = 30000

if __name__ == "__main__":
    launch = run_path(str(Path(__file__).with_name("atm_bd_bootstrap.py")))["launch"]
    launch("phase_cron_impl.py", hook=False)
