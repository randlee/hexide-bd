"""Drive current core start/stop registration with controlled ATM calls."""

import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

from atm_bd import cli

ROOT = Path(__file__).parents[1]


def test_start_registers_all_three_profile_hook_files_and_stop_disables_them(
    tmp_path, monkeypatch
):
    variables = tmp_path / "phase-vars.json"
    variables.write_text(
        json.dumps(
            {
                "phase": "hooks",
                "team": "test-team",
                "root": "root",
                "phase_lead": "lead",
            }
        )
    )
    template = tmp_path / "phase.toml.j2"
    template.write_bytes((ROOT / "references/phase.toml.j2").read_bytes())
    phase = tmp_path / ".atm-bd/phase-hooks.toml"
    phase.parent.mkdir()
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
            str(phase),
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    spec = importlib.util.spec_from_file_location(
        "registered_hexide", ROOT / "__init__.py"
    )
    profile = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(profile)

    def loaded(config, cwd):
        context = SimpleNamespace(
            config=config,
            plugin=config.plugin.settings,
            team=config.team,
            beads_repo=cwd,
            main_repo=cwd,
        )
        return SimpleNamespace(profile=profile.PhaseProfile(), context=context)

    monkeypatch.setenv("ATM_IDENTITY", "lead")
    monkeypatch.setattr(cli, "_load_profile", loaded)
    monkeypatch.setattr(cli, "_check_installed_version", lambda *args, **kwargs: None)
    monkeypatch.setattr(cli, "_record_installed_python", lambda *args: None)
    monkeypatch.setattr(cli, "_validate_beads", lambda *args: None)
    monkeypatch.setattr(cli.atm, "validate_phase_lead", lambda *args: None)

    def module_path(module, *args):
        path = ROOT / (module.rsplit(".", 1)[1] + ".py")
        assert path.is_file()
        return path.resolve()

    monkeypatch.setattr(cli.atm, "_module_path", module_path)
    calls, registered = [], set()

    def run(args, team, name, cwd):
        assert (team, name, cwd) == ("test-team", "hooks", tmp_path)
        calls.append(args)
        if args[:3] == ["atm", "hook", "register"]:
            registered.add(args[3])
        elif args[:3] == ["atm", "hook", "disable"]:
            registered.clear()
        return subprocess.CompletedProcess(args, 0, "{}", "")

    monkeypatch.setattr(cli.atm, "_run", run)
    cli.start("hooks", cwd=tmp_path)
    assert registered == {"task.close", "task.assign", "task.start"}
    registrations = [args for args in calls if args[:3] == ["atm", "hook", "register"]]
    assert {Path(args[args.index("--module") + 1]).name for args in registrations} == {
        "task_close_hook.py",
        "task_assign_hook.py",
        "task_start_hook.py",
    }
    cli.stop("hooks", cwd=tmp_path)
    assert not registered
    assert ["atm", "hook", "disable", "--phase", "hooks"] in calls
