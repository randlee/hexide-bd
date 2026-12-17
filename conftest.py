"""Shared isolated source staging and wheel build for package tests."""

import shutil
import sys
import subprocess
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent


@pytest.fixture(autouse=True)
def source_profile_resources(monkeypatch):
    """Resolve profile resources for the source-only cron harness."""
    if cron := sys.modules.get("hexide_bd_tests.simple_cron"):
        monkeypatch.setattr(
            cron, "files", lambda name: ROOT / "plugins" / name.replace("_", "-")
        )


@pytest.fixture
def prepare_install():
    def prepare(repo, base, *, seed=True):
        home, binary = base / "home", base / "bin"
        home.mkdir(parents=True, exist_ok=True)
        binary.mkdir(parents=True, exist_ok=True)
        for name, body in (
            ("bd", '[ "$*" = "config get issue_prefix" ] || exit 1\necho test'),
            ("git", "exit 1"),
        ):
            executable = binary / name
            executable.write_text("#!/bin/sh\n" + body + "\n")
            executable.chmod(0o755)
        env = {
            **os.environ,
            "HOME": str(home),
            "PATH": f"{binary}:{os.environ['PATH']}",
            "PYTHONNOUSERSITE": "1",
            "UV_CACHE_DIR": os.environ.get(
                "UV_CACHE_DIR", str(Path.home() / ".cache/uv")
            ),
        }
        if seed:
            # Cached-language fallback: https://github.com/randlee/atm-bd/issues/360
            sha = "a" * 40
            checkout = home / ".cache/atm-bd/marketplace" / sha
            market = checkout / ".claude-plugin"
            market.mkdir(parents=True)
            (market / "marketplace.json").write_text(
                json.dumps(
                    {"plugins": [{"name": "sc-rust", "source": "./packages/sc-rust"}]}
                )
            )
            package = checkout / "packages/sc-rust"
            (package / "skills/sc-rust").mkdir(parents=True)
            (package / "skills/sc-rust/SKILL.md").write_text(
                "---\nname: sc-rust\n---\n"
            )
            (package / "manifest.yaml").write_text(
                'name: sc-rust\nversion: "1.0.0"\nartifacts:\n  skills:\n    - skills/sc-rust/SKILL.md\n'
            )
            (repo / "pyproject.toml").write_text(
                '[project]\nname="test"\nversion="1.0.0"\n'
            )
            state = repo / ".atm-bd/installed.toml"
            state.parent.mkdir(exist_ok=True)
            state.write_text(f'[languages.rust]\nsha="{sha}"\nref="main"\n')
        return env

    return prepare


@pytest.fixture
def staged_source(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    for name in ("pyproject.toml", "setup.py", "LICENSE"):
        shutil.copy2(ROOT / name, source / name)
    for package in ("hexide-bd", "hexide-bd-lite", "hexide-bd-swarm"):
        shutil.copytree(
            ROOT / "plugins" / package,
            source / "plugins" / package,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".sc-compose"),
            symlinks=True,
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
        )
        return next(wheels.glob("hexide_bd-*.whl"))

    return build


def fake_selector(repo, python):
    """Install a stand-in for atm-bd's profile-python.py that selects `python` for any profile."""
    script = repo / ".claude/skills/atm-beads/scripts/profile-python.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(f"def selected(root, profile):\n    return {str(python)!r}\n")
