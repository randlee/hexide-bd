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
        for kind in ("skills", "agents", "references", "diagrams"):
            for source in (ASSETS / kind).rglob("*"):
                if source.is_file() and "__pycache__" not in source.parts:
                    assert f"hexide_bd/{source.relative_to(ASSETS).as_posix()}" in names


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
    subprocess.run(
        [
            str(python),
            "-c",
            """
from pathlib import Path
from types import SimpleNamespace as NS
from importlib.metadata import PackageNotFoundError, distribution
try:
    distribution("atm-bd-types")
except PackageNotFoundError:
    pass
else:
    raise AssertionError("separate atm-bd-types distribution must not be installed")
from atm_bd import atm, cli
import hexide_bd.phase_cron
import hexide_bd.task_close_hook

for name in ('hexide_bd.task_close_hook', 'hexide_bd.phase_cron'):
    assert atm._module_path(name).is_file()
from hexide_bd import PhaseProfile
profile = PhaseProfile()
assert [f.id for f in profile.validate(NS(plugin={}))] == ['missing-root', 'missing-lead']
assert profile.validate(NS(plugin={'root': 'root', 'lead': 'lead'})) == []
entry = NS(package='hexide_bd', class_name='PhaseProfile')
config = NS(plugin=NS(profile=entry, settings={'root': 'root', 'lead': 'lead'}), team='team', phase='p',
            hooks=[NS(name=NS(as_str=lambda: 'task.close'), module='hexide_bd.task_close_hook', timeout_ms=2500)],
            cron=[NS(module='hexide_bd.phase_cron')])
assert atm.validate_phase(config) is None
cli.phase.load = lambda *_: config
cli.phase.main_repo = lambda _config, root: root
cli._check_installed_version = lambda *_args, **_kwargs: None
cli._validate_beads = lambda *_: None
calls = []
atm.register_phase = lambda *_: calls.append('register')
atm.disable_phase = lambda *_: calls.append('disable')
cli.start('p', cwd=Path.cwd())
cli.stop('p', cwd=Path.cwd())
assert calls == ['register', 'disable']
""",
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
