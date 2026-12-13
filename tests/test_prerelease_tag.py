"""Checks for selecting prerelease versions."""

import importlib.util
import sys
from pathlib import Path


def test_registry_lookup_uses_project_name(tmp_path, monkeypatch):
    script = Path(__file__).resolve().parents[1] / "scripts/prerelease_tag.py"
    spec = importlib.util.spec_from_file_location("prerelease_tag", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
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


def test_version_bump_updates_all_three_metadata_files(tmp_path, monkeypatch):
    import json
    import tomllib

    script = Path(__file__).resolve().parents[1] / "scripts/prerelease_tag.py"
    spec = importlib.util.spec_from_file_location("prerelease_tag_bump", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    project = tmp_path / "pyproject.toml"
    project.write_text(
        '[tool.example]\nversion = "9.0.0"\n[project]\nname = "example-project"\nversion = "1.2.3"\n'
    )
    profile = tmp_path / "plugins/hexide-bd/profile.toml"
    profile.parent.mkdir(parents=True)
    profile.write_text('name = "example"\nversion = "1.2.3"\n')
    plugin = profile.parent / ".claude-plugin/plugin.json"
    plugin.parent.mkdir()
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
    assert json.loads(plugin.read_text())["version"] == "1.2.4"
    assert ("git", "add", str(project), str(profile), str(plugin)) in calls
