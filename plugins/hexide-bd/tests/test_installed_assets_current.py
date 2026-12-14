"""Committed profile assets match a fresh install of the current wheel."""

import tomllib
import zipfile
from pathlib import Path

import yaml
from atm_bd import plugins

ROOT = Path(__file__).resolve().parents[3]


def test_committed_profile_assets_match_fresh_install(
    tmp_path, monkeypatch, staged_source, build_wheel
):
    unpacked = tmp_path / "unpacked"
    with zipfile.ZipFile(build_wheel(staged_source)) as wheel:
        wheel.extractall(unpacked)
    monkeypatch.setattr(
        plugins, "registry", lambda: {"hexide-bd-lite": unpacked / "hexide_bd/assets"}
    )
    # Offline/no-language install: https://github.com/randlee/atm-bd/issues/360
    monkeypatch.setattr(plugins, "_declared_languages", lambda *_: set())
    target = tmp_path / "repo"
    target.mkdir()
    plugins.install("hexide-bd-lite", target)
    manifest = tomllib.loads((target / ".atm-bd/installed.toml").read_text())
    paths = manifest["atm-bd"]["plugins"]["hexide-bd-lite"]["sha256"]
    assert ".claude/skills/hexide-bd-lite/SKILL.md" in paths
    for relative in paths:
        if relative.startswith((".claude/", ".codex/", ".cursor/")):
            committed = ROOT / relative
            fresh = target / relative
            if relative.endswith("/agents/registry.yaml"):
                # Registries merge entries from other installed packages.
                current, expected = (
                    yaml.safe_load(path.read_text()) for path in (committed, fresh)
                )
                for section, entries in expected.items():
                    for name, value in entries.items():
                        assert current[section][name] == value
            else:
                assert committed.read_bytes() == fresh.read_bytes(), relative
