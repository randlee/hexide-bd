"""Committed profile assets match a fresh install of the current wheel."""

import tomllib
import zipfile
import re
from pathlib import Path

import yaml
from atm_bd import plugins

ROOT = Path(__file__).resolve().parents[3]


def test_committed_profile_assets_match_fresh_install(
    tmp_path, monkeypatch, staged_source, build_wheel, prepare_install
):
    unpacked = tmp_path / "unpacked"
    with zipfile.ZipFile(build_wheel(staged_source)) as wheel:
        wheel.extractall(unpacked)
    monkeypatch.setattr(
        plugins,
        "registry",
        lambda: {
            "hexide-bd-lite": unpacked / "hexide_bd/assets",
            "hexide-bd-swarm": unpacked / "hexide_bd_swarm/assets",
        },
    )
    target = tmp_path / "repo"
    target.mkdir()
    env = prepare_install(target, tmp_path)
    for key in ("HOME", "PATH", "UV_CACHE_DIR"):
        monkeypatch.setenv(key, env[key])
    plugins.install("hexide-bd-lite", target)
    plugins.install("hexide-bd-swarm", target)
    manifest = tomllib.loads((target / ".atm-bd/installed.toml").read_text())
    paths = manifest["atm-bd"]["plugins"]["hexide-bd-lite"]["sha256"]
    assert ".claude/skills/hexide-bd-lite/SKILL.md" in paths
    for harness in (".claude", ".codex", ".cursor"):
        assert (target / harness / "skills/hexide-bd-swarm/SKILL.md").read_bytes() == (
            ROOT / harness / "skills/hexide-bd-swarm/SKILL.md"
        ).read_bytes()
    assert (
        target / ".atm-bd/hexide-bd/formulas/hexide-wave.formula.toml.j2"
    ).read_bytes() == (
        ROOT / "plugins/hexide-bd/bases/hexide-bd/formulas/hexide-wave.formula.toml.j2"
    ).read_bytes()
    for role in (ROOT / "plugins/hexide-bd/roles").glob("*.md"):
        assert (
            target / ".atm-bd/hexide-bd-swarm/roles" / role.name
        ).read_bytes() == role.read_bytes()
    for source in (ROOT / "plugins/hexide-bd/references").iterdir():
        if source.is_file():
            for harness in (".claude", ".codex", ".cursor"):
                old = f"{harness}/references/{source.name}"
                assert not (ROOT / old).exists() or old in paths, old
    for kind, old_dir in (
        ("roles", "roles"),
        ("formulas", "skills/hexide-bd-lite/formulas"),
    ):
        for source in (
            (
                ROOT / "plugins/hexide-bd/bases/hexide-bd"
                if kind == "formulas"
                else ROOT / "plugins/hexide-bd"
            )
            / kind
        ).iterdir():
            if source.is_file():
                for harness in (".claude", ".codex", ".cursor"):
                    old = f"{harness}/{old_dir}/{source.name}"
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

    installed_text = [
        target / p
        for p in paths
        if p.endswith(".md") and ("/skills/" in p or "/agents/" in p or "/roles/" in p)
    ]
    for source in installed_text:
        text = source.read_text()
        names = re.findall(r"`((?:\.\./)+[\w./-]+)`", text)
        names += re.findall(r"\]\(((?:\.\./)+[\w./-]+)\)", text)
        names += re.findall(r"`((?:modes|references|skills|agents)/[\w./-]+)`", text)
        for name in names:
            # Repo-owned guideline is not shipped; tracked by hxd-phase-rpt.55.
            if name.endswith("docs/guidelines/code-growth.md"):
                continue
            # Plan-hardening owns its own guidelines; it is not part of this install.
            if name == "skills/plan-hardening/sprint-planning-guidelines.md":
                continue
            assert (source.parent / name).exists(), (source, name)
        for name in re.findall(r"(?:\.claude|\.atm-bd)/[\w./-]+", text):
            name = name.rstrip(".,")
            # Phase files are created later with a phase-specific name.
            if name in (".atm-bd/phase-", ".atm-bd/hexide-wave-"):
                continue
            if not name.startswith(external):
                assert (target / name).exists(), (source, name)
