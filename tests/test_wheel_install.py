"""Exercise the published asset contract with a locally built atm-bd wheel."""

import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "plugins" / "hexide-bd"
ASSET_KINDS = ("skills", "agents", "references", "diagrams", "formulas")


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


@pytest.fixture(params=[False, True], ids=["clean", "render-log"])
def package_source(tmp_path, request):
    source = tmp_path / "source"
    source.mkdir()
    for name in ("pyproject.toml", "LICENSE"):
        shutil.copy2(ROOT / name, source / name)
    shutil.copytree(
        ROOT / "plugins" / "hexide-bd",
        source / "plugins" / "hexide-bd",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".sc-compose"),
    )
    if request.param:
        log = (
            source / "plugins/hexide-bd/diagrams/.sc-compose/logs/sc-compose.log.jsonl"
        )
        log.parent.mkdir(parents=True)
        log.write_text('{"message":"controlled render log"}\n')
    return source


@pytest.fixture
def asset_inventory(package_source):
    return expected_assets(package_source / "plugins/hexide-bd")


@pytest.fixture
def wheel(tmp_path, package_source):
    wheels = tmp_path / "wheels"
    subprocess.run(
        [
            "uv",
            "build",
            "--offline",
            "--wheel",
            "--out-dir",
            str(wheels),
            str(package_source),
        ],
        check=True,
    )
    wheel = next(wheels.glob("hexide_bd_lite-*.whl"))
    return wheel


def test_wheel_contains_all_assets(wheel, asset_inventory):
    assert asset_inventory
    with zipfile.ZipFile(wheel) as archive:
        for relative, content in asset_inventory.items():
            assert archive.read(f"hexide_bd/assets/{relative.as_posix()}") == content
        for relative in (
            "hexide_identity.py",
            "atm_bd_bootstrap.py",
            "task_start_hook_impl.py",
            "task_close_hook_impl.py",
            "dev_fix_task_close.py",
            "qa_task_close.py",
            "simple_cron.py",
            "review_impl.py",
            "hexide_qa_roster.py",
            "hexide_assignment_store.py",
            "hexide_prepare_assignment.py",
            "task_start_hook.py",
        ):
            assert (
                archive.read(f"hexide_bd/{relative}")
                == (ASSETS / relative).read_bytes()
            )
        assert not any(".sc-compose" in name for name in archive.namelist())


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


def test_wheel_installs_all_skills_and_agents(tmp_path, wheel, asset_inventory):
    atm_wheel = os.environ.get("ATM_BD_WHEEL")
    if not atm_wheel:
        pytest.skip("set ATM_BD_WHEEL to a local atm-bd wheel with plugin installation")
    venv = tmp_path / "venv"
    subprocess.run(
        ["uv", "venv", "--offline", "--python", sys.executable, str(venv)], check=True
    )
    python = venv / "bin" / "python"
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
    repo = tmp_path / "repo"
    repo.mkdir()
    sentinel = repo / "existing.txt"
    sentinel.write_text("preserve")
    home = tmp_path / "home"
    home.mkdir()
    env = {**os.environ, "HOME": str(home), "PYTHONNOUSERSITE": "1"}
    install = [
        str(venv / "bin" / "atm-bd"),
        "install",
        "hexide-bd-lite",
        "--repo",
        str(repo),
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
    assert "unknown plugin" in failed.stderr
    assert list(repo.iterdir()) == [sentinel] and sentinel.read_text() == "preserve"
    assert list(home.iterdir()) == []
    subprocess.run(install, env=env, check=True)
    for hook in ("close", "start"):
        script = repo / ".claude/skills/hexide-bd-lite/scripts" / f"task.{hook}.py"
        result = subprocess.run(
            [str(python), str(script), f"task.{hook}"],
            input="{}",
            cwd=repo,
            env=env,
            text=True,
            capture_output=True,
            check=True,
        )
        assert json.loads(result.stdout)["result"] == "pass-through"
    reviewer = repo / ".claude/agents/hexide-bd-reviewer.md"
    assert (
        reviewer.read_bytes() == (ASSETS / "agents/hexide-bd-reviewer.md").read_bytes()
    )
    if shutil.which("sc-compose"):
        variables = repo / "reviewer-vars.json"
        subprocess.run(
            [
                str(python),
                "-c",
                """
import json, sys
from pathlib import Path
from hexide_bd.hexide_qa_roster import filing_reviewers
beads = {
    'fix': {'labels': ['stage:fix'], 'metadata': {'wave': 2}, 'dependencies': [{'type': 'related', 'depends_on_id': 'finding'}]},
    'finding': {'labels': [], 'metadata': {'reviewer': 'hexide-bd-reviewer'}},
}
reviewers = filing_reviewers(beads, 2, lambda bid, data: data[bid]['metadata'])
Path(sys.argv[1]).write_text(json.dumps({'task_id': 'qa', 'worktree_path': '/wave', 'base_commit': 'base', 'frozen_commit': 'frozen', 'branch': 'wave/1', 'report_bead': 'findings', 'phase_lead': 'lead', 'reviewers': reviewers}))
""",
                str(variables),
            ],
            check=True,
        )
        rendered = subprocess.run(
            [
                "sc-compose",
                "render",
                "--strict",
                "--file",
                str(repo / ".claude/references/quality-wave-review-assignment.xml.j2"),
                "--var-file",
                str(variables),
            ],
            cwd=repo,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        assert "<reviewer><![CDATA[hexide-bd-reviewer]]></reviewer>" in rendered
        assert ".claude/agents/<reviewer>.md" in rendered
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
from hexide_bd import PhaseProfile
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
(root / '.atm-bd/python').write_text(sys.executable + '\\n')
result = subprocess.run([sys.executable, str(cron)], cwd=root, env={'PATH': os.defpath},
                        input='{}', text=True, capture_output=True, check=True)
assert json.loads(result.stdout)['result'] == 'pass-through'

""",
            str(repo),
        ],
        check=True,
    )
    for relative, content in asset_inventory.items():
        if relative.parts[0] in ("skills", "agents", "references"):
            target = repo / ".claude" / relative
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


def test_runtime_asset_lookups_from_installed_wheel(tmp_path, wheel):
    atm_wheel = os.environ.get("ATM_BD_WHEEL")
    if not atm_wheel:
        pytest.skip("set ATM_BD_WHEEL to a compatible local framework wheel")
    venv = tmp_path / "venv"
    subprocess.run(
        ["uv", "venv", "--offline", "--python", sys.executable, str(venv)], check=True
    )
    python = venv / "bin/python"
    subprocess.run(
        ["uv", "pip", "install", "--offline", "--python", str(python), atm_wheel],
        check=True,
    )
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--offline",
            "--no-deps",
            "--python",
            str(python),
            str(wheel),
        ],
        check=True,
    )
    subprocess.run(
        [
            str(python),
            "-c",
            """
from hexide_bd import review_impl
assert (review_impl.ROOT / 'agents/hexide-bd-reviewer.md').is_file()
assert (review_impl.ROOT / 'agents/hexide-bd-reviewer-aggressive.md').is_file()
assert (review_impl.ROOT / 'references/hexide-review-run-prompt.txt').is_file()
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
for mode in ('normal', 'aggressive'):
    inputs = {'hexide_root': '/hexide', 'worktree_path': '/source', 'revision': 'abc', 'scope': ['crates/core'], 'repository_name': 'repo', 'reduce': ['core'], 'records_root': '/records', 'mode': mode}
    task = ET.Element('atm-task')
    ET.SubElement(task, 'launcher', model='sonnet')
    ET.SubElement(task, 'inputs').text = json.dumps(inputs)
    ET.SubElement(task, 'output-path').text = '/tmp/review.json'
    assignment = Path('assignment.xml')
    ET.ElementTree(task).write(assignment)
    assert review_impl.launch(assignment, runner=lambda args, **kwargs: subprocess.CompletedProcess(args, 0, '{}', '')) == '{}'
""",
        ],
        cwd=tmp_path,
        env={**os.environ, "PYTHONNOUSERSITE": "1"},
        check=True,
    )
