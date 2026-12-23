"""Checks for selecting prerelease versions."""

import importlib.util
import json
import tomllib

import pytest
import sys
from pathlib import Path


def load_script():
    script = Path(__file__).resolve().parents[1] / "scripts/prerelease_tag.py"
    spec = importlib.util.spec_from_file_location("prerelease_tag", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_registry_lookup_uses_project_name(tmp_path, monkeypatch):
    module = load_script()
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "example-project"\nversion = "1.2.3"\n'
    )
    urls = []

    def run(*args):
        if args[:3] == ("git", "rev-parse", "--show-toplevel"):
            return str(tmp_path)
        if args[:3] == ("git", "branch", "--show-current"):
            return "feature"
        return ""

    monkeypatch.setattr(module, "run", run)
    monkeypatch.setattr(module, "registry_has", lambda url: urls.append(url) or False)
    monkeypatch.setattr(sys, "argv", ["prerelease_tag.py"])
    module.main()
    assert urls == ["https://pypi.org/pypi/example-project/1.2.3/json"]


def test_version_bump_updates_all_four_metadata_files(tmp_path, monkeypatch):
    module = load_script()
    project = tmp_path / "pyproject.toml"
    project.write_text(
        '[tool.example]\nversion = "9.0.0"\n[project]\nname = "example-project"\nversion = "1.2.3"\n'
    )
    profile = tmp_path / "plugins/hexide-bd-lite/assets/profile.toml"
    profile.parent.mkdir(parents=True)
    profile.write_text('name = "example"\nversion = "1.2.3"\n')
    swarm = tmp_path / "plugins/hexide-bd-swarm/assets/profile.toml"
    swarm.parent.mkdir(parents=True)
    swarm.write_text('name = "example-swarm"\nversion = "1.2.3"\n')
    plugin = tmp_path / "plugins/hexide-bd/.claude-plugin/plugin.json"
    plugin.parent.mkdir(parents=True)
    plugin.write_text(json.dumps({"name": "example", "version": "1.2.3"}))
    calls = []

    def run(*args):
        calls.append(args)
        if args[:3] == ("git", "rev-parse", "--show-toplevel"):
            return str(tmp_path)
        if args[:3] == ("git", "branch", "--show-current"):
            return "feature"
        return ""

    monkeypatch.setattr(module, "run", run)
    monkeypatch.setattr(module, "registry_has", lambda url: "/1.2.3/" in url)
    monkeypatch.setattr(sys, "argv", ["prerelease_tag.py"])
    module.main()
    assert tomllib.loads(project.read_text())["project"]["version"] == "1.2.4"
    assert tomllib.loads(project.read_text())["tool"]["example"]["version"] == "9.0.0"
    assert tomllib.loads(profile.read_text())["version"] == "1.2.4"
    assert tomllib.loads(swarm.read_text())["version"] == "1.2.4"
    assert json.loads(plugin.read_text())["version"] == "1.2.4"
    assert ("git", "add", str(project), str(profile), str(swarm), str(plugin)) in calls


@pytest.mark.parametrize("version", [None, "1.2", "v1.2.3"])
def test_invalid_version_has_actionable_error(tmp_path, monkeypatch, version):
    module = load_script()
    line = "" if version is None else f'version = "{version}"\n'
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "example"\n' + line)
    monkeypatch.setattr(module, "run", lambda *args: str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["prerelease_tag.py", "--dry-run"])
    with pytest.raises(SystemExit) as error:
        module.main()
    assert str(error.value) == f"Project version {version or ''!r} is not X.Y.Z"
