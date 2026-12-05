"""Controlled tests for smoke evidence and scratch-only database safety."""

import subprocess
from types import SimpleNamespace

import pytest
import run_phase_commands as smoke
from fixtures.hexide_phase import Phase


def test_all_commands_run_and_zero_exit_without_beads_is_not_evidence(
    tmp_path, monkeypatch
):
    calls = []

    def command(args, repo, env):
        calls.append(args[1])
        if args[1] == "console":
            raise FileNotFoundError("controlled missing console dependency")
        return subprocess.CompletedProcess(
            args, 2 if args[1] == "queues" else 0, "empty phase", "controlled refusal"
        )

    monkeypatch.setattr(smoke, "command", command)
    results = smoke.run(SimpleNamespace(repo=tmp_path, env={}), tmp_path / "atm-bd")
    assert calls == ["queues", "console", "cron"]
    assert results["queues"]["returncode"] == 2
    assert results["queues"]["stderr"] == "controlled refusal"
    assert results["console"]["returncode"] is None
    assert results["console"]["error"] == "controlled missing console dependency"
    assert results["cron"]["returncode"] == 0
    assert results["cron"]["bead_ids_seen"] == []


def test_server_mode_binary_is_refused_before_database_initialization(
    tmp_path, monkeypatch
):
    calls = []

    def checked(self, args):
        calls.append(args)
        return "This bd uses a managed Dolt server."

    monkeypatch.setattr(Phase, "checked", checked)
    with pytest.raises(ValueError, match="server-mode bd is refused"):
        Phase(
            tmp_path / "scratch",
            tmp_path / "bd",
            tmp_path / "atm-bd",
            tmp_path / "phase.j2",
        )
    assert calls == [["bd", "init", "--help"]]
