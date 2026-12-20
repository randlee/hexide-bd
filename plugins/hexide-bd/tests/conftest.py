"""Make repository-only tools available without shadowing shared test helpers."""

import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
# Existing bootstrap tests import this helper from the nearest conftest module.
fake_selector = runpy.run_path(str(ROOT / "conftest.py"))["fake_selector"]
