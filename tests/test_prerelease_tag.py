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
