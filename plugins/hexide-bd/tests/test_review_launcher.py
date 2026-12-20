"""hxd-r0v6: the installed review.py reaches hexide_bd/review_impl.py with no repo bootstrap file."""

import shutil
import subprocess
import sys
from pathlib import Path

LAUNCHER = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "hexide-bd"
    / "scripts"
    / "review.py"
)


def test_installed_launcher_runs_package_review_impl(tmp_path):
    repo = tmp_path / "repo"
    scripts = repo / ".claude" / "skills" / "hexide-bd" / "scripts"
    scripts.mkdir(parents=True)
    shutil.copy(LAUNCHER, scripts / "review.py")
    bootstrap = repo / ".claude/skills/hexide-bd-lite/scripts"
    bootstrap.mkdir(parents=True)
    shutil.copy(LAUNCHER.parents[2] / "hexide-bd-lite/scripts/bootstrap.py", bootstrap)
    from conftest import fake_selector

    fake_selector(repo, sys.executable)
    pkg = tmp_path / "site" / "hexide_bd"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "review_impl.py").write_text(
        "import sys\nprint('IMPL', __file__.endswith('review_impl.py'), sys.argv[1:])\n"
    )
    r = subprocess.run(
        [sys.executable, str(scripts / "review.py"), "a.xml"],
        check=False,
        cwd=repo,
        capture_output=True,
        text=True,
        env={"PYTHONPATH": str(tmp_path / "site")},
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "IMPL True ['a.xml']"


def test_missing_recorded_interpreter_names_the_remedy(tmp_path):
    r = subprocess.run(
        [sys.executable, str(LAUNCHER), "a.xml"],
        check=False,
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 1 and "PHASE_CONFIG_INVALID" in r.stderr
