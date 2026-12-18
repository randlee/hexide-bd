"""Render the copied phase template and load its runtime contract."""

import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest
from atm_bd_types import Refusal, load_phase_config

import atm_bd.profile as atm_bd_profile

ROOT = Path(__file__).parents[1]
TEMPLATE = ROOT / "references/phase.toml.j2"
spec = importlib.util.spec_from_file_location(
    "hexide_phase_profile", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)]
)
profile = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = profile
spec.loader.exec_module(profile)


@pytest.mark.parametrize("selected_profile", [None, "hexide-bd-swarm", "named-profile"])
@pytest.mark.parametrize("external_repo", [None, '../code "quoted"\\directory'])
@pytest.mark.parametrize(
    "integration_branch", [None, "", "integrate/phase-template-test"]
)
def test_rendered_phase_loads_and_validates_the_shipped_hook_and_cron(
    tmp_path, monkeypatch, external_repo, integration_branch, selected_profile
):
    values = {
        "phase": "template-test",
        "team": "template-team",
        "root": "project-phase-template-test",
        "phase_lead": "phase-lead",
    }
    if selected_profile is not None:
        values["profile"] = selected_profile
    if integration_branch is not None:
        values["integration_branch"] = integration_branch
    if external_repo is not None:
        values.update(external_repo=external_repo)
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
    assert data["root"] == values["root"]
    assert data["plan"] == "plans/phase-template-test/phase-template-test.jsonl"
    assert data["phase-lead"] == values["phase_lead"]
    assert "lead" not in data["plugin"] and "phase-lead" not in data["plugin"]
    context = SimpleNamespace(
        config=config,
        plugin=config.plugin.settings,
        team=config.team,
        beads_repo=tmp_path,
        main_repo=tmp_path,
    )

    # root at top level turns on atm-bd plan checks; a fake Bd proves they run.
    class Reached(Exception):
        pass

    class FakeBd:
        def __init__(self, *args, **kwargs):
            pass

        def phase(self, *args, **kwargs):
            raise Reached

    monkeypatch.setattr(atm_bd_profile, "Bd", FakeBd)
    with pytest.raises(Reached):
        profile.PhaseProfile().validate(context)
    assert config.plugin.profile == (selected_profile or "hexide-bd-lite")
    assert "hooks" not in data and "cron" not in data
    assert config.plugin.settings == {}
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


@pytest.mark.parametrize("selected_profile", ["hexide-bd-lite", "hexide-bd-swarm"])
def test_queue_warnings_supply_wheel_template_directory(
    tmp_path, monkeypatch, selected_profile
):
    monkeypatch.setattr(
        importlib.import_module(profile.__name__ + ".simple_cron"),
        "Bd",
        lambda repo, *, deadline: SimpleNamespace(ready=lambda phase: []),
    )
    observed = {}

    def assign(envelope, beads, root, caller, *, extra_values, deadline):
        observed.update(extra_values({}), assigned_by=caller)
        return [], [{"body": "controlled warning"}]

    monkeypatch.setattr(
        importlib.import_module(profile.__name__ + ".simple_cron").cron_collect,
        "assign_actions",
        assign,
    )
    ctx = SimpleNamespace(
        config=SimpleNamespace(
            phase="p", plugin=SimpleNamespace(profile="wrong-profile")
        ),
        profile=selected_profile,
        beads_repo=tmp_path,
        team="t",
        identity="lead",
    )
    assert profile.PhaseProfile().queue_warnings(ctx) == ["controlled warning"]
    assert observed["templates"] == str(ROOT / "references")
    assert observed["assigned_by"] == f"{selected_profile}.cron"


@pytest.mark.parametrize("hook", ["close", "start", "assign"])
def test_installed_hook_launcher_uses_selected_python_and_preserves_request(
    tmp_path, hook
):
    import os
    import sys

    package = tmp_path / "hexide_bd"
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / f"task_{hook}_hook_impl.py").write_text(
        "def run(stdin):\n    return stdin\n"
    )
    from conftest import fake_selector

    fake_selector(tmp_path, sys.executable)
    launcher_phase(tmp_path, "hexide-bd-lite")
    script = ROOT / "skills" / "hexide-bd-lite" / "scripts" / f"task.{hook}.py"
    request = '{"phase":"bo","request":"controlled"}'
    result = subprocess.run(
        [sys.executable, str(script), f"task.{hook}"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        input=request,
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == request + "\n"


def launcher_phase(root, profile):
    (root / ".atm-bd").mkdir(exist_ok=True)
    (root / ".atm-bd/phase-bo.toml").write_text(
        f'phase = "bo"\nteam = "t"\nroot = "r"\nplan = "p"\n[plugin]\nprofile = "{profile}"\n'
    )


@pytest.mark.parametrize("hook", ["close", "start", "assign"])
def test_installed_hook_launcher_reports_missing_interpreter(tmp_path, hook):
    """No interpreter for the profile: refuse with a remedy, never warn (rule 3)."""
    import sys

    script = ROOT / "skills" / "hexide-bd-lite" / "scripts" / f"task.{hook}.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        input='{"phase":"bo"}',
        capture_output=True,
        text=True,
        check=True,
    )
    reply = json.loads(result.stdout)
    assert result.stderr == "" and reply["result"] == "refused"
    assert reply["message"].startswith("CACHE_UNAVAILABLE:")
    assert "atm-bd install" in reply["message"]


@pytest.mark.parametrize("hook", ["close", "start", "assign"])
@pytest.mark.parametrize("profile", ["hexide-bd-lite", "atm-bd-lite", None])
def test_launcher_reads_profile_before_hexide_loads(tmp_path, hook, profile):
    """Rand 16 Dec: atm_bd reads the profile first; only a hexide phase loads hexide."""
    import os
    import sys

    from conftest import fake_selector

    package = tmp_path / "hexide_bd"
    package.mkdir()
    (package / "__init__.py").write_text("raise ImportError('hexide broken')\n")
    fake_selector(tmp_path, sys.executable)
    if profile:
        launcher_phase(tmp_path, profile)
    script = ROOT / "skills" / "hexide-bd-lite" / "scripts" / f"task.{hook}.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        input='{"phase":"bo"}',
        capture_output=True,
        text=True,
        check=True,
    )
    reply = json.loads(result.stdout)
    assert result.stderr == ""
    if profile != "hexide-bd-lite":
        assert reply == {"result": "not-applicable"}
    else:
        assert reply["result"] == "refused"
        assert reply["message"].startswith("CACHE_UNAVAILABLE: hexide broken.")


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


def test_queue_warnings_render_ready_dev_from_wheel(
    tmp_path, monkeypatch, staged_source, build_wheel
):
    import os
    import sys
    import zipfile

    unpacked = tmp_path / "wheel"
    with zipfile.ZipFile(build_wheel(staged_source)) as wheel:
        wheel.extractall(unpacked)
    package = unpacked / "hexide_bd"
    spec = importlib.util.spec_from_file_location(
        "test_wheel_hexide",
        package / "__init__.py",
        submodule_search_locations=[str(package)],
    )
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    bead = {
        "id": "dev-1",
        "assignee": "dev",
        "metadata": {
            "phase": "p",
            "template": "references/dev-assignment.xml.j2",
            "branch": "wave/1",
            "base_commit": "abc",
            "module": "core",
            "paths": "core",
            "commands": "pytest",
            "phase_lead": "lead",
            "retry_limit": "1",
        },
    }
    monkeypatch.setattr(
        importlib.import_module(module.__name__ + ".simple_cron"),
        "Bd",
        lambda repo, *, deadline: SimpleNamespace(ready=lambda phase: [bead]),
    )
    binary = tmp_path / "bin"
    binary.mkdir()
    for name, body in (
        (
            "atm",
            'if [ "$1" = members ]; then echo \'{"members":[{"name":"dev"}]}\'; else echo "[]"; fi',
        ),
        ("git", 'printf "worktree /wave\\nbranch refs/heads/wave/1\\n\\n"'),
    ):
        path = binary / name
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(0o755)
    monkeypatch.setenv("PATH", f"{binary}:{os.environ['PATH']}")
    actions = []
    cron = importlib.import_module(module.__name__ + ".simple_cron")
    assign = cron.cron_collect.assign_actions

    def capture(*args, **kwargs):
        result = assign(*args, **kwargs)
        actions.extend(result[0])
        return result

    monkeypatch.setattr(cron.cron_collect, "assign_actions", capture)
    ctx = SimpleNamespace(
        config=SimpleNamespace(phase="p"),
        profile="hexide-bd-lite",
        beads_repo=tmp_path,
        team="t",
        identity="lead",
    )
    assert module.PhaseProfile().queue_warnings(ctx) == []
    source = actions[0]["request"]["message_source"]["Template"]
    variables = tmp_path / "vars.json"
    variables.write_text(json.dumps(source["explicit_values"]))
    result = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            source["canonical_template_path"],
            "--var-file",
            str(variables),
        ],
        capture_output=True,
        text=True,
        cwd=unpacked,
    )
    assert result.returncode == 0, result.stderr


def test_launcher_doctor_reports_broken_hexide_import(tmp_path):
    """atm doctor still gets its own failure shape when hexide cannot load."""
    import os
    import sys

    from conftest import fake_selector

    package = tmp_path / "hexide_bd"
    package.mkdir()
    (package / "__init__.py").write_text("raise ImportError('hexide broken')\n")
    fake_selector(tmp_path, sys.executable)
    script = ROOT / "skills" / "hexide-bd-lite" / "scripts" / "task.close.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(tmp_path)},
        input='{"hook":"doctor"}',
        capture_output=True,
        text=True,
        check=True,
    )
    reply = json.loads(result.stdout)
    assert reply["success"] is False and reply["findings"] == []
    assert "hexide broken" in reply["message"] and "atm-bd install" in reply["message"]


@pytest.mark.parametrize("profile", ["hexide-bd-lite", "atm-bd-lite"])
def test_launcher_without_hexide_interpreter_asks_atm_bd(tmp_path, profile):
    """Rand 16 Dec: no hexide interpreter, so atm-bd's recorded one reads the profile."""
    import sys

    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/python").write_text(sys.executable + "\n")
    launcher_phase(tmp_path, profile)
    script = ROOT / "skills" / "hexide-bd-lite" / "scripts" / "task.start.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        input='{"phase":"bo"}',
        capture_output=True,
        text=True,
        check=True,
    )
    reply = json.loads(result.stdout)
    assert result.stderr == ""
    if profile == "atm-bd-lite":
        assert reply == {"result": "not-applicable"}
    else:
        assert reply["result"] == "refused"
        assert reply["message"].startswith("CACHE_UNAVAILABLE: select hexide-bd-lite")
        assert "atm-bd install" in reply["message"]
