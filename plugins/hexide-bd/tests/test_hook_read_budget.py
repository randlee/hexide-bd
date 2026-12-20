"""A stalled bead read leaves room for hook startup and the refusal reply."""

import subprocess
from types import SimpleNamespace

import pytest
from atm_bd_types import Outcome
from hexide_test_support import load


def test_stalled_read_returns_cache_refusal_within_request_budget(monkeypatch):
    checks = load("hexide_checks")
    monkeypatch.setattr(checks, "DEADLINE", 1.4)
    observed = []

    class StalledBd:
        def __init__(self, cwd, deadline):
            observed.append(deadline)

        def show(self, ids):
            assert ids == ["hxd-probe"]
            raise subprocess.TimeoutExpired("bd show", observed[0])

    monkeypatch.setattr(checks, "Bd", StalledBd)
    reply = checks.start(SimpleNamespace(task_id="hxd-probe", phase="g"), None)

    assert "CACHE_UNAVAILABLE" in str(reply)
    assert len(observed) == 1
    assert observed[0] + 0.6 < 2.15


@pytest.mark.parametrize("stalled_command", ["git", "atm"])
def test_close_command_timeout_returns_cache_refusal(
    monkeypatch, tmp_path, stalled_command
):
    checks, io = load("hexide_checks"), load("hexide_hook_io")
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-g.toml").write_text('phase = "g"\n')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(io, "monotonic", lambda: 0.0)
    monkeypatch.setattr(io, "DEADLINE", 1.4)
    observed = []

    def runner(args, **kwargs):
        observed.append((args[0], kwargs["timeout"]))
        if args[0] == stalled_command:
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(io.subprocess, "run", runner)
    req = SimpleNamespace(
        phase="g",
        task_id="hxd-probe",
        caller="senary",
        caller_team="hexide-bd",
        outcome=Outcome.COMPLETED,
        template_type=lambda: "dev-close",
    )
    variables = load("hexide_models").DevClose(
        phase="g", fixed="a" * 40, certify="I certify bead hxd-probe is closed"
    )
    reply = checks.close(req, variables)

    assert "CACHE_UNAVAILABLE" in str(reply)
    assert observed[-1][0] == stalled_command
    assert [name for name, _ in observed] == (
        ["git"] if stalled_command == "git" else ["git", "atm"]
    )
    assert all(timeout == io.DEADLINE for _, timeout in observed)
    assert io.DEADLINE + 0.6 < 2.15


def test_close_read_and_command_share_hook_budget(monkeypatch, tmp_path):
    checks, io = load("hexide_checks"), load("hexide_hook_io")
    clock, observed = [0.0], []
    monkeypatch.setattr(io, "monotonic", lambda: clock[0])
    monkeypatch.setattr(io, "DEADLINE", 1.4)
    monkeypatch.setattr(checks, "DEADLINE", io.DEADLINE)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-g.toml").write_text('phase = "g"\n')

    class SlowBd:
        def __init__(self, cwd, **kwargs):
            observed.append(kwargs)

        def show(self, ids):
            clock[0] = 1.0
            return [{"id": "hxd-probe", "status": "closed", "labels": ["stage:dev"]}]

    def runner(args, **kwargs):
        observed.append(kwargs["timeout"])
        clock[0] += kwargs["timeout"]
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    monkeypatch.setattr(checks, "Bd", SlowBd)
    monkeypatch.setattr(io.subprocess, "run", runner)
    req = SimpleNamespace(
        phase="g",
        task_id="hxd-probe",
        caller="senary",
        outcome=Outcome.COMPLETED,
        template_type=lambda: "dev-close",
    )
    variables = load("hexide_models").DevClose(phase="g", fixed="a" * 40)
    reply = checks.close(req, variables)

    assert "CACHE_UNAVAILABLE" in str(reply)
    assert observed[0] == {"deadline": io.DEADLINE}
    assert observed[1] == io.DEADLINE - 1.0
    assert 0 < observed[1] <= 0.4
    assert clock[0] == io.DEADLINE
    assert io.DEADLINE + 0.6 < 2.15
