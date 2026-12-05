"""Exercise the published asset contract with a locally built atm-bd wheel."""

import os
from pathlib import Path
import subprocess
import shutil
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "plugins" / "hexide-bd"


@pytest.fixture
def wheel(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    for name in ("pyproject.toml", "LICENSE"):
        shutil.copy2(ROOT / name, source / name)
    shutil.copytree(
        ROOT / "plugins" / "hexide-bd",
        source / "plugins" / "hexide-bd",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    wheels = tmp_path / "wheels"
    subprocess.run(
        ["uv", "build", "--offline", "--wheel", "--out-dir", str(wheels), str(source)],
        check=True,
    )
    wheel = next(wheels.glob("hexide_bd_lite-*.whl"))
    return wheel


def test_wheel_contains_all_assets(wheel):
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        for kind in ("skills", "agents", "references"):
            for source in (ASSETS / kind).rglob("*"):
                if source.is_file() and "__pycache__" not in source.parts:
                    assert (
                        f"hexide_bd_assets/{source.relative_to(ASSETS).as_posix()}"
                        in names
                    )


def test_wheel_installs_all_skills_and_agents(tmp_path, wheel):
    atm_wheel = os.environ.get("ATM_BD_WHEEL")
    if not atm_wheel:
        pytest.skip("set ATM_BD_WHEEL to a local atm-bd wheel with plugin installation")
    venv = tmp_path / "venv"
    subprocess.run(
        ["uv", "venv", "--offline", "--python", sys.executable, str(venv)], check=True
    )
    python = venv / "bin" / "python"
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--offline",
            "--python",
            str(python),
            atm_wheel,
            str(wheel),
        ],
        check=True,
    )
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(
        [
            str(venv / "bin" / "atm-bd"),
            "install",
            "hexide-bd-lite",
            "--repo",
            str(repo),
        ],
        check=True,
    )
    for kind in ("skills", "agents", "references"):
        for source in (ASSETS / kind).rglob("*"):
            if source.is_file() and "__pycache__" not in source.parts:
                target = repo / ".claude" / source.relative_to(ASSETS)
                assert target.read_bytes() == source.read_bytes(), str(target)
