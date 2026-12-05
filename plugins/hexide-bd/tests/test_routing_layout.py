"""Checks for the renamed plugin's installed artifact and legacy profile paths."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_artifacts_exist():
    manifest = (ROOT / "manifest.yaml").read_text()
    paths = re.findall(r"^    - ((?:skills|agents|references)/[^\n]+)$", manifest, re.M)
    assert paths and all((ROOT / path).is_file() for path in paths)
