"""Exercise the documented distribution upgrade using real wheels."""

import json
import os
import subprocess
import sys
from pathlib import Path


def test_clean_install_and_upgrade_provide_one_profile(tmp_path):
    env = {**os.environ, "HOME": str(tmp_path), "PYTHONNOUSERSITE": "1"}
    env.pop("PYTHONPATH", None)
    tools = tmp_path / "bin"
    tools.mkdir()
    bd = tools / "bd"
    bd.write_text(
        '#!/bin/sh\n[ "$*" = "config get issue_prefix" ] || exit 2\necho hxd\n'
    )
    bd.chmod(0o755)
    env["PATH"] = f"{tools}{os.pathsep}{env['PATH']}"

    def run(*args):
        return subprocess.run(
            args, check=True, cwd=tmp_path, env=env, capture_output=True, text=True
        ).stdout

    wheels = tmp_path / "wheels"
    run(
        "uv",
        "build",
        "--wheel",
        "--out-dir",
        str(wheels),
        str(Path(__file__).resolve().parents[1]),
    )
    wheel = next(wheels.glob("hexide_bd-*.whl"))
    probe = "from importlib.metadata import distributions; import json; print(json.dumps([(d.metadata['Name'],e.value) for d in distributions() for e in d.entry_points if e.group=='atm_bd.plugins' and e.name=='hexide-bd-lite']))"
    for upgrade in (False, True):
        venv = tmp_path / ("upgrade" if upgrade else "clean")
        run("uv", "venv", "--seed", "--python", sys.executable, str(venv))
        python = str(venv / "bin/python")
        if upgrade:
            run(python, "-m", "pip", "install", "hexide-bd-lite==0.1.10")
            run(python, "-m", "pip", "uninstall", "-y", "hexide-bd-lite")
        run(python, "-m", "pip", "install", str(wheel))
        assert json.loads(run(python, "-c", probe)) == [
            ["hexide-bd", "hexide_bd:PhaseProfile"]
        ]
        if not upgrade:
            repo = tmp_path / "repo"
            repo.mkdir()
            run(
                str(venv / "bin/atm-bd"),
                "install",
                "hexide-bd-lite",
                "--repo",
                str(repo),
            )
