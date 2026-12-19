"""Exercise the published asset contract with a locally built atm-bd wheel.

The wheel fixture builds with --no-build-isolation, so the interpreter running
pytest needs the dependencies in plugins/hexide-bd/tests/requirements.txt."""

import configparser
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import tomllib
import zipfile

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "plugins" / "hexide-bd"
ASSET_KINDS = ("skills", "agents", "references", "diagrams", "formulas", "bases")


def expected_assets(root):
    """Snapshot shipped files, excluding dot-directory logs and Python caches."""
    return {
        source.relative_to(root): source.read_bytes()
        for kind in ASSET_KINDS
        for source in (root / kind).rglob("*")
        if source.is_file()
        and source.suffix != ".pyc"
        and not any(
            part.startswith(".") or part == "__pycache__"
            for part in source.relative_to(root).parts
        )
    }


def assert_base_resources(repo, recorded, profile):
    sources = ASSETS / "bases/hexide-bd-base/resources"
    resources = [path for path in sources.rglob("*") if path.is_file()]
    assert resources
    for source in resources:
        relative = source.relative_to(sources)
        destination = Path(".atm-bd/hexide-bd-base/resources") / relative
        assert destination.as_posix() in recorded
        assert (repo / destination).read_bytes() == source.read_bytes()
    lite_resources = repo / ".atm-bd/hexide-bd-lite/resources"
    if profile == "hexide-bd-lite":
        assert {path.name for path in lite_resources.iterdir()} == {"pour.md"}
        assert (lite_resources / "pour.md").read_bytes() == (
            ROOT / "plugins/hexide-bd-lite/assets/resources/pour.md"
        ).read_bytes()
    else:
        assert not lite_resources.exists()
    if profile == "hexide-bd-swarm":
        assert (repo / ".atm-bd/hexide-bd-swarm/resources/pour.md").read_bytes() == (
            ROOT / "plugins/hexide-bd-swarm/assets/resources/pour.md"
        ).read_bytes()
    else:
        assert not (repo / ".atm-bd/hexide-bd-swarm/resources").exists()
    assert not (sources / "pour.md").exists()


@pytest.fixture(params=[False, True], ids=["clean", "render-log"])
def package_source(staged_source, request):
    if request.param:
        log = (
            staged_source
            / "plugins/hexide-bd/diagrams/.sc-compose/logs/sc-compose.log.jsonl"
        )
        log.parent.mkdir(parents=True)
        log.write_text('{"message":"controlled render log"}\n')
    return staged_source


@pytest.fixture
def asset_inventory(package_source, wheel):
    assets = expected_assets(package_source / "plugins/hexide-bd")
    with zipfile.ZipFile(wheel) as archive:
        assets[Path("skills/hexide-bd-lite/SKILL.md")] = archive.read(
            "hexide_bd_lite/assets/skills/hexide-bd-lite/SKILL.md"
        )
    return assets


@pytest.fixture
def wheel(package_source, build_wheel):
    return build_wheel(package_source)


def test_wheel_contains_all_assets(wheel, asset_inventory):
    assert asset_inventory
    with zipfile.ZipFile(wheel) as archive:
        for relative, content in asset_inventory.items():
            prefix = (
                "hexide_bd_lite/assets"
                if relative == Path("skills/hexide-bd-lite/SKILL.md")
                else "hexide_bd"
                if relative.parts[0] == "bases"
                else "hexide_bd/assets"
            )
            assert archive.read(f"{prefix}/{relative.as_posix()}") == content
            if relative.parts[0] == "bases":
                for package in ("hexide_bd_lite", "hexide_bd_swarm"):
                    assert archive.read(f"{package}/{relative.as_posix()}") == content
            if relative.parts[:3] == ("skills", "hexide-bd-lite", "scripts"):
                assert (
                    archive.read(
                        f"hexide_bd_swarm/assets/skills/hexide-bd-swarm/scripts/{relative.name}"
                    )
                    == content
                )
                assert (
                    archive.read(
                        f"hexide_bd_lite/assets/skills/hexide-bd-lite/scripts/{relative.name}"
                    )
                    == content
                )
        assert "hexide_bd/hexide_identity.py" not in archive.namelist()
        for relative in (
            "hexide_checks.py",
            "simple_cron.py",
            "review_impl.py",
        ):
            assert (
                archive.read(f"hexide_bd/{relative}")
                == (ASSETS / relative).read_bytes()
            )
        assert not any(".sc-compose" in name for name in archive.namelist())
        assert not any(
            "probe." in name or "/probe/" in name for name in archive.namelist()
        )
        assert not any(
            b"/probe/" in archive.read(name)
            for name in archive.namelist()
            if name.endswith(".py")
        )


def test_wheel_does_not_bundle_sc_rust_qa_agents_or_templates(wheel):
    # These names are owned by synaptic-canvas/packages/sc-rust/manifest.yaml.
    shared = {
        "rust-architect.md",
        "rust-code-reviewer.md",
        "rust-code-explorer.md",
        "rust-developer.md",
        "rust-qa-agent.md",
        "rust-best-practices-agent.md",
        "rust-service-hardening-agent.md",
        "rust-qa-assignment.json.j2",
        "rust-best-practices-assignment.json.j2",
        "rust-service-hardening-assignment.json.j2",
        "quality-mgr.rust.md",
    }
    with zipfile.ZipFile(wheel) as archive:
        paths = [Path(name) for name in archive.namelist()]
    assert not [
        path for path in paths if "sc-rust" in path.parts or path.name in shared
    ]


@pytest.fixture
def installed_venv(tmp_path, wheel):
    atm_wheel = os.environ.get("ATM_BD_WHEEL")
    if not atm_wheel:
        pytest.skip("set ATM_BD_WHEEL to a local atm-bd wheel with plugin installation")
    venv = tmp_path / "venv"
    subprocess.run(
        ["uv", "venv", "--offline", "--python", sys.executable, str(venv)], check=True
    )
    python = venv / "bin/python"
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--offline",
            "--python",
            str(python),
            atm_wheel,
            str(wheel),
        ],
        check=True,
    )
    return venv


def test_wheel_installs_all_skills_and_agents_from_cached_language(
    tmp_path, wheel, asset_inventory, installed_venv, prepare_install
):
    venv = installed_venv
    python = venv / "bin/python"
    repo = tmp_path / "repo"
    repo.mkdir()
    sentinel = repo / "existing.txt"
    sentinel.write_text("preserve")
    home = tmp_path / "home"
    env = prepare_install(repo, tmp_path, seed=False)
    install = [
        str(venv / "bin" / "atm-bd"),
        "install",
        "hexide-bd-lite",
        "--repo",
        str(repo),
        "--wheel",
        str(wheel),
    ]
    failed = subprocess.run(
        [
            str(venv / "bin" / "atm-bd"),
            "install",
            "missing-profile",
            "--repo",
            str(repo),
        ],
        env=env,
        text=True,
        capture_output=True,
    )
    assert failed.returncode != 0
    version = subprocess.check_output(
        [
            str(python),
            "-c",
            "from importlib.metadata import version; print(version('atm-bd'))",
        ],
        text=True,
    ).strip()
    expected = (
        "PROFILE_UNAVAILABLE"
        if tuple(map(int, version.split(".")[:3])) >= (0, 25, 23)
        else "PLUGIN_UNAVAILABLE"
    )
    assert expected in failed.stderr
    assert list(repo.iterdir()) == [sentinel] and sentinel.read_text() == "preserve"
    assert list(home.iterdir()) == []
    env = prepare_install(repo, tmp_path)
    env["PIP_FIND_LINKS"] = str(Path(os.environ["ATM_BD_WHEEL"]).parent)
    subprocess.run(install, env=env, check=True)
    manifest = tomllib.loads((repo / ".atm-bd/installed.toml").read_text())
    recorded = manifest["atm-bd"]["plugins"]["hexide-bd-lite"]["sha256"]
    assert_base_resources(repo, recorded, "hexide-bd-lite")

    def installed(relative):
        candidates = [
            f".claude/{relative}",
            f".atm-bd/hexide-bd-lite/{relative}",
            f".claude/skills/hexide-bd-lite/{relative}",
        ]
        if relative.startswith("skills/"):
            for kind in ("references", "resources"):
                if f"/{kind}/" in relative:
                    candidates.append(
                        f".atm-bd/hexide-bd-lite/{kind}/{Path(relative).name}"
                    )
        return repo / next(path for path in candidates if path in recorded)

    result = subprocess.run(
        [
            str(python),
            "-c",
            "import sys; from atm_bd.route_hook import worker; print(worker(sys.stdin.read()))",
        ],
        input='{"hook":"doctor"}',
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
        check=True,
    )
    assert json.loads(result.stdout) == {
        "success": True,
        "message": "ok",
        "findings": [],
    }
    reviewer = repo / ".claude/agents/hexide-bd-reviewer.md"
    assert (
        reviewer.read_bytes() == (ASSETS / "agents/hexide-bd-reviewer.md").read_bytes()
    )
    if shutil.which("sc-compose"):
        variables = repo / "reviewer-vars.json"
        templates = subprocess.check_output(
            [
                str(python),
                "-c",
                "import hexide_bd; from pathlib import Path; print(Path(hexide_bd.__file__).parent / 'assets/references')",
            ],
            env=env,
            text=True,
        ).strip()
        variables.write_text(
            json.dumps(
                {
                    "phase": "p",
                    "task_id": "qa",
                    "worktree_path": "/wave",
                    "base_commit": "base",
                    "frozen_commit": "frozen",
                    "branch": "wave/1",
                    "report_bead": "findings",
                    "phase_lead": "lead",
                    "reviewers": ["hexide-bd-reviewer"],
                    "templates": templates,
                }
            )
        )
        rendered = subprocess.run(
            [
                "sc-compose",
                "render",
                "--strict",
                "--file",
                str(installed("references/quality-wave-review-assignment.xml.j2")),
                "--var-file",
                str(variables),
            ],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        assert "<reviewer><![CDATA[hexide-bd-reviewer]]></reviewer>" in rendered
        assert "<harness>/agents/<reviewer>.md" in rendered
    subprocess.run(
        [
            str(python),
            "-c",
            """
from pathlib import Path
from types import SimpleNamespace as NS
import json
import os
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, distribution
try:
    distribution("atm-bd-types")
except PackageNotFoundError:
    pass
else:
    raise AssertionError("separate atm-bd-types distribution must not be installed")
from atm_bd.profile import CoreProfile
import hexide_bd
from hexide_bd_lite import PhaseProfile
assert PhaseProfile is hexide_bd.PhaseProfile
import hexide_bd.simple_cron
root = Path(sys.argv[1])
profile = PhaseProfile()
assert isinstance(profile, CoreProfile)
ctx = NS(config=NS(phase='p'), beads_repo=root, profile='hexide-bd-lite')
commands = profile.start(ctx)
cron = root / '.claude/skills/hexide-bd-lite/scripts/cron.py'
assert cron.is_file()
assert any(command[:3] == ['atm', 'cron', 'start'] and str(cron) in command for command in commands)
assert profile.stop(ctx) == []
result = subprocess.run([sys.executable, str(cron)], cwd=root, env={'PATH': os.defpath},
                        input='{"hook":"cron.stop"}', text=True, capture_output=True, check=True)
assert json.loads(result.stdout) == {'stop': False}

""",
            str(repo),
        ],
        check=True,
    )
    for relative, content in asset_inventory.items():
        if relative.parts[0] in ("skills", "agents", "references"):
            target = installed(relative.as_posix())
            if relative == Path("agents/registry.yaml"):
                actual, expected = (
                    yaml.safe_load(target.read_text()),
                    yaml.safe_load(content),
                )
                for section, entries in expected.items():
                    for name, value in entries.items():
                        assert actual[section][name] == value
            else:
                assert target.read_bytes() == content, str(target)


def test_expected_asset_inventory_ignores_a_controlled_render_log(tmp_path):
    expected = {
        Path("skills/demo/SKILL.md"): b"skill",
        Path("agents/dev.md"): b"agent",
        Path("references/assignment.xml.j2"): b"template",
        Path("diagrams/phase.yaml"): b"diagram",
    }
    for relative, content in expected.items():
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    assert expected_assets(tmp_path) == expected
    log = tmp_path / "diagrams/.sc-compose/logs/sc-compose.log.jsonl"
    log.parent.mkdir(parents=True)
    log.write_text('{"message":"controlled render log"}\n')
    assert expected_assets(tmp_path) == expected


def test_runtime_asset_lookups_from_installed_wheel(tmp_path, installed_venv):
    python = installed_venv / "bin/python"
    subprocess.run(
        [
            str(python),
            "-c",
            """
from hexide_bd import review_impl
assert (review_impl.ROOT / 'agents/hexide-bd-reviewer.md').is_file()
assert (review_impl.ROOT / 'agents/hexide-bd-reviewer-aggressive.md').is_file()
assert not (review_impl.ROOT / 'references/hexide-review-run-prompt.txt.j2').is_file()
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
for mode in ('normal', 'aggressive'):
    inputs = {'hexide_root': '/hexide', 'branch': 'wave/1', 'revision': 'abc', 'scope': ['crates/core'], 'repository_name': 'repo', 'reduce': ['core'], 'records_root': '/records', 'mode': mode}
    task = ET.Element('atm-task')
    ET.SubElement(task, 'launcher', model='sonnet')
    ET.SubElement(task, 'inputs').text = json.dumps(inputs)
    ET.SubElement(task, 'output-path').text = '/tmp/review.json'
    assignment = Path('assignment.xml')
    ET.ElementTree(task).write(assignment)
    assert review_impl.launch(assignment, lookup={'wave/1': '/source'}.__getitem__, runner=lambda args, **kwargs: subprocess.CompletedProcess(args, 0, '{}', '')) == '{}'
""",
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONNOUSERSITE": "1"},
        check=True,
    )


def test_fresh_swarm_install_shares_agents_and_references(
    wheel, tmp_path, prepare_install
):
    unpacked = tmp_path / "unpacked"
    with zipfile.ZipFile(wheel) as archive:
        archive.extractall(unpacked)
    repo = tmp_path / "repo"
    repo.mkdir()
    env = prepare_install(repo, tmp_path)
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
            "from atm_bd import plugins; plugins.install('hexide-bd-swarm', Path(sys.argv[2]))",
            str(unpacked),
            str(repo),
        ],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    manifest = tomllib.loads((repo / ".atm-bd/installed.toml").read_text())
    recorded = manifest["atm-bd"]["plugins"]["hexide-bd-swarm"]["sha256"]
    assert_base_resources(repo, recorded, "hexide-bd-swarm")
    for harness in (".claude", ".codex", ".cursor"):
        for agent in (ASSETS / "agents").glob("*.md"):
            target = f"{harness}/agents/{agent.name}"
            assert target in recorded
            assert (repo / target).read_bytes() == agent.read_bytes()
        for skill in ("hexide-bd", "hexide-bd-planning"):
            target = f"{harness}/skills/{skill}/SKILL.md"
            assert target in recorded
            assert (repo / target).read_bytes() == (
                ASSETS / "skills" / skill / "SKILL.md"
            ).read_bytes()
        for reference in (ASSETS / "references").iterdir():
            if reference.is_file():
                target = f"{harness}/skills/hexide-bd-swarm/references/{reference.name}"
                assert target in recorded
                assert (repo / target).read_bytes() == reference.read_bytes()


def test_lite_profile_has_its_own_package(wheel):
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        assert {
            "hexide_bd_lite/__init__.py",
            "hexide_bd_lite/assets/profile.toml",
            "hexide_bd_lite/assets/skills/hexide-bd-lite/SKILL.md",
        } <= names
        assert "hexide_bd/assets/profile.toml" not in names
        assert "hexide_bd/assets/skills/hexide-bd-lite/SKILL.md" not in names
        assert "hexide_bd_swarm/assets/profile.toml" in names
        lite = ROOT / "plugins/hexide-bd-lite"
        assert (
            archive.read("hexide_bd_lite/__init__.py")
            == (lite / "__init__.py").read_bytes()
        )
        assert (
            archive.read("hexide_bd_lite/assets/profile.toml")
            == (lite / "assets/profile.toml").read_bytes()
        )
        for script in (ASSETS / "skills/hexide-bd-lite/scripts").glob("*.py"):
            assert (
                archive.read(
                    f"hexide_bd_lite/assets/skills/hexide-bd-lite/scripts/{script.name}"
                )
                == script.read_bytes()
            )
        config = configparser.ConfigParser()
        entry = next(
            name for name in names if name.endswith(".dist-info/entry_points.txt")
        )
        config.read_string(archive.read(entry).decode())
        assert dict(config["atm_bd.plugins"]) == {
            "hexide-bd-lite": "hexide_bd_lite:PhaseProfile",
            "hexide-bd-swarm": "hexide_bd_swarm:PhaseProfile",
        }
