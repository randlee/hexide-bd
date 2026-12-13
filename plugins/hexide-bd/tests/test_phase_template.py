"""Render the copied phase template and load its runtime contract."""

import importlib.util
import json
import subprocess
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest
from atm_bd_types import Refusal, load_phase_config

ROOT = Path(__file__).parents[1]
TEMPLATE = ROOT / "references/phase.toml.j2"
spec = importlib.util.spec_from_file_location(
    "hexide_phase_profile", ROOT / "__init__.py"
)
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


@pytest.mark.parametrize("external_repo", [None, '../code "quoted"\\directory'])
@pytest.mark.parametrize(
    "integration_branch", [None, "", "integrate/phase-template-test"]
)
def test_rendered_phase_loads_and_validates_the_shipped_hook_and_cron(
    tmp_path, external_repo, integration_branch
):
    values = {
        "phase": "template-test",
        "team": "template-team",
        "root": "project-phase-template-test",
        "phase_lead": "phase-lead",
    }
    values["reduce"] = ["core:20", "api:10"]
    values.update(consumers=["/consumer"])
    if integration_branch is not None:
        values["integration_branch"] = integration_branch
    if external_repo is not None:
        values.update(external_repo=external_repo, retry_limit='3 tries, "slow"')
    template = tmp_path / "phase.toml.j2"
    template.write_bytes(TEMPLATE.read_bytes())
    variables = tmp_path / "phase-vars.json"
    variables.write_text(json.dumps(values))
    path = tmp_path / ".atm-bd/phase-template-test.toml"
    path.parent.mkdir()
    subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(template),
            "--var-file",
            str(variables),
            "--output",
            str(path),
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    data = tomllib.loads(path.read_text())
    config = load_phase_config(str(path))
    assert not isinstance(config, Refusal), config
    assert config.phase == values["phase"] and config.team == values["team"]
    assert config.external_repo == external_repo
    assert config.integration_branch == (integration_branch or None)
    assert data.get("integration_branch") == (integration_branch or None)
    assert "integration_branch" not in data["plugin"]
    assert config.phase_lead == values["phase_lead"]
    assert data["phase-lead"] == values["phase_lead"]
    assert "lead" not in data["plugin"] and "phase-lead" not in data["plugin"]
    context = SimpleNamespace(
        config=config,
        plugin=config.plugin.settings,
        team=config.team,
        beads_repo=tmp_path,
        main_repo=tmp_path,
    )
    assert profile.PhaseProfile().validate(context) == []
    assert config.plugin.profile == "hexide-bd-lite"
    assert "hooks" not in data and "cron" not in data
    assert config.plugin.settings == {
        "root": values["root"],
        "reduce": values.get("reduce", []),
        "consumers": values["consumers"],
        "retry_limit": values.get("retry_limit", "10 tries, 1 minute apart"),
    }
    assert ("external_repo" in data) == (external_repo is not None)


def test_profile_inherits_framework_defaults():
    from atm_bd.profile import CoreProfile

    assert isinstance(profile.PhaseProfile(), CoreProfile)
    for name in (
        "install",
        "start",
        "stop",
        "validate",
        "cron",
        "queues",
        "console",
        "session_context",
    ):
        assert getattr(profile.PhaseProfile, name) is getattr(CoreProfile, name)


@pytest.mark.parametrize("hook", ["close", "start", "assign"])
def test_installed_hook_launcher_uses_recorded_python_and_preserves_request(
    tmp_path, hook
):
    import os
    import sys

    package = tmp_path / "hexide_bd"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / f"task_{'start' if hook == 'assign' else hook}_hook.py").write_text(
        "import sys\nprint(sys.stdin.read(), end='')\n"
    )
    config = tmp_path / ".atm-bd"
    config.mkdir()
    (config / "python").write_text(sys.executable)
    script = ROOT / "skills" / "hexide-bd-lite" / "scripts" / f"task.{hook}.py"
    result = subprocess.run(
        [sys.executable, str(script), f"task.{hook}"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        input='{"request":"controlled"}',
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == '{"request":"controlled"}'


@pytest.mark.parametrize("hook", ["close", "start", "assign"])
def test_installed_hook_launcher_reports_missing_interpreter(tmp_path, hook):
    import sys

    script = ROOT / "skills" / "hexide-bd-lite" / "scripts" / f"task.{hook}.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        input="{}",
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(result.stdout) == {"result": "not-applicable"}
    assert "PHASE_CONFIG_INVALID" in result.stderr
    assert "atm-bd install" in result.stderr
    assert "Traceback" not in result.stderr


def test_core_profile_registers_installed_hooks_without_cron(tmp_path):
    scripts = tmp_path / ".claude/skills/hexide-bd-lite/scripts"
    scripts.mkdir(parents=True)
    for hook in ("close", "assign", "start"):
        (scripts / f"task.{hook}.py").touch()
    ctx = SimpleNamespace(
        config=SimpleNamespace(phase="p"),
        profile="hexide-bd-lite",
        beads_repo=tmp_path,
    )
    commands = profile.PhaseProfile().start(ctx)
    assert [command[2:4] for command in commands] == [
        ["register", "task.close"],
        ["register", "task.assign"],
        ["register", "task.start"],
    ]
    assert all("cron" not in command for command in commands)


def test_rendered_phase_writes_tables_in_reduce_and_consumers_as_toml(tmp_path):
    values = {
        "phase": "t",
        "team": "team",
        "root": "root",
        "phase_lead": "lead",
        "reduce": [{"crate": "core", "limit": 20, "kinds": ["a", "b"]}, "api:10"],
        "consumers": [{"repo": "/consumer", "nested": {"on": True}}],
    }
    variables = tmp_path / "vars.json"
    variables.write_text(json.dumps(values))
    path = tmp_path / "phase.toml"
    template = tmp_path / "phase.toml.j2"
    template.write_bytes(TEMPLATE.read_bytes())
    subprocess.run(
        ["sc-compose", "render", "--strict", "--file", str(template),
         "--var-file", str(variables), "--output", str(path)],
        cwd=tmp_path, check=True, capture_output=True, text=True,
    )
    plugin = tomllib.loads(path.read_text())["plugin"]
    assert plugin["reduce"] == values["reduce"]
    assert plugin["consumers"] == values["consumers"]
