"""Checks for the renamed plugin's installed artifact and legacy profile paths."""

from pathlib import Path
import importlib.util
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_manifest_artifacts_and_profile_paths_exist():
    manifest = (ROOT / "manifest.yaml").read_text()
    paths = re.findall(r"^    - ((?:skills|agents|references)/[^\n]+)$", manifest, re.M)
    assert paths and all((ROOT / path).is_file() for path in paths)
    profile = ROOT / "skills/hexide-bd/scripts/profile.toml"
    data = tomllib.loads(profile.read_text())
    assert all((profile.parent / path).is_file() for path in data["hooks"].values())
    assert all((profile.parent / path).is_file() for path in data["templates"].values())


def test_legacy_phase_resolves_shared_assignment_path(tmp_path, monkeypatch):
    script = ROOT / "skills/hexide-bd/scripts/hexide_task_close_hook.py"
    spec = importlib.util.spec_from_file_location("legacy_close_hook", script)
    hook = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(hook)
    phase = tmp_path / ".atm-bd/phase-test.toml"
    phase.parent.mkdir()
    profile = ROOT / "skills/hexide-bd/scripts/profile.toml"
    phase.write_text(
        f'profile = "hexide-lite"\nprofile_path = "{profile}"\nroot = "root"\nlead = "lead"\n'
    )
    monkeypatch.chdir(tmp_path)
    assignment = hook.phase_file("test")["assignment"]
    assert assignment == (ROOT / "references/dev-assignment.xml.j2").resolve()
    assert assignment.read_bytes()
