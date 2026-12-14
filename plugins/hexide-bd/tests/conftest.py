"""Shared isolated source staging and wheel build for package tests."""

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def staged_source(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    for name in ("pyproject.toml", "setup.py", "LICENSE"):
        shutil.copy2(ROOT / name, source / name)
    shutil.copytree(
        ROOT / "plugins/hexide-bd",
        source / "plugins/hexide-bd",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".sc-compose"),
    )
    return source


@pytest.fixture
def build_wheel(tmp_path):
    def build(source):
        wheels = tmp_path / "wheels"
        subprocess.run(
            [
                "uv",
                "build",
                "--offline",
                "--no-build-isolation",
                "--wheel",
                "--out-dir",
                str(wheels),
                str(source),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return next(wheels.glob("hexide_bd-*.whl"))

    return build
