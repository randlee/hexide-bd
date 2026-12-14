"""Committed profile assets match a fresh install of the current wheel."""

import tomllib
import zipfile
import json
import os
import re
from pathlib import Path

import yaml
from atm_bd import plugins

ROOT = Path(__file__).resolve().parents[3]


def prepare_install(target, tmp_path, monkeypatch):
    tmp_path.mkdir(parents=True, exist_ok=True)
    home = tmp_path / "home"
    sha = "a" * 40
    checkout = home / ".cache/atm-bd/marketplace" / sha
    market = checkout / ".claude-plugin"
    market.mkdir(parents=True)
    (market / "marketplace.json").write_text(
        json.dumps({"plugins": [{"name": "sc-rust", "source": "./packages/sc-rust"}]})
    )
    package = checkout / "packages/sc-rust"
    (package / "skills/sc-rust").mkdir(parents=True)
    (package / "skills/sc-rust/SKILL.md").write_text("---\nname: sc-rust\n---\n")
    (package / "manifest.yaml").write_text(
        'name: sc-rust\nversion: "1.0.0"\nartifacts:\n  skills:\n    - skills/sc-rust/SKILL.md\n'
    )
    (target / "pyproject.toml").write_text('[project]\nname="test"\nversion="1.0.0"\n')
    state = target / ".atm-bd/installed.toml"
    state.parent.mkdir()
    state.write_text(f'[languages.rust]\nsha="{sha}"\nref="main"\n')
    binary = tmp_path / "bin"
    binary.mkdir()
    for name, body in (
        ("bd", '[ "$*" = "config get issue_prefix" ] || exit 1\necho test'),
        ("git", "exit 1"),
    ):
        executable = binary / name
        executable.write_text("#!/bin/sh\n" + body + "\n")
        executable.chmod(0o755)
    monkeypatch.setenv(
        "UV_CACHE_DIR", os.environ.get("UV_CACHE_DIR", str(Path.home() / ".cache/uv"))
    )
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("PATH", f"{binary}:{os.environ['PATH']}")


def test_committed_profile_assets_match_fresh_install(
    tmp_path, monkeypatch, staged_source, build_wheel
):
    unpacked = tmp_path / "unpacked"
    with zipfile.ZipFile(build_wheel(staged_source)) as wheel:
        wheel.extractall(unpacked)
    monkeypatch.setattr(
        plugins, "registry", lambda: {"hexide-bd-lite": unpacked / "hexide_bd/assets"}
    )
    target = tmp_path / "repo"
    target.mkdir()
    prepare_install(target, tmp_path, monkeypatch)
    plugins.install("hexide-bd-lite", target)
    manifest = tomllib.loads((target / ".atm-bd/installed.toml").read_text())
    paths = manifest["atm-bd"]["plugins"]["hexide-bd-lite"]["sha256"]
    assert ".claude/skills/hexide-bd-lite/SKILL.md" in paths
    for source in (ROOT / "plugins/hexide-bd/references").iterdir():
        if source.is_file():
            for harness in (".claude", ".codex", ".cursor"):
                old = f"{harness}/references/{source.name}"
                assert not (ROOT / old).exists() or old in paths, old
    # Repo-owned policy and assets supplied by other packages are outside this install.
    external = (
        ".claude/project/",
        ".claude/assets/sc-rust/",
        ".claude/skills/atm-bd-orchestration/",
        ".claude/skills/atm-beads/",
    )
    for kind in ("references", "roles", "agents", "skills"):
        for source in (ROOT / "plugins/hexide-bd" / kind).rglob("*"):
            if source.is_file() and source.suffix != ".py":
                for name in re.findall(r"\.claude/[\w./-]+", source.read_text()):
                    name = name.rstrip(".,")
                    if not name.startswith(external):
                        assert (target / name).exists(), (source, name)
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
