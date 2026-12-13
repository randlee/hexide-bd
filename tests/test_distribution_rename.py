"""Check distribution identity and offline upgrade entry points."""

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_release_distribution_names_agree():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["name"]
    artifacts = tomllib.loads((ROOT / "release/publish-artifacts.toml").read_text())
    consumer = json.loads((ROOT / "release/sc-publish-consumer-input.json").read_text())
    for data in (artifacts, consumer):
        assert data["project"]["name"] == project
        assert [item["package"] for item in data["python_packages"]] == [project]
        assert [item["name"] for item in data["python_distributions"]] == [project]
    script = (ROOT / "scripts/prerelease_tag.py").read_text()
    assert 'tomllib.loads(pyproject_text)["project"]["name"]' in script
    assert "pypi.org/pypi/{project_name}/{version}/json" in script
