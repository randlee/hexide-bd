"""Make repository-only tools available without shadowing shared test helpers."""

from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
# Existing bootstrap tests import this helper from the nearest conftest module.
fake_selector = runpy.run_path(str(ROOT / "conftest.py"))["fake_selector"]


import pytest


@pytest.fixture(autouse=True)
def controlled_hook_clock(monkeypatch):
    from hexide_test_support import load

    monkeypatch.setattr(load("hexide_hook_io"), "monotonic", lambda: 100.0)
