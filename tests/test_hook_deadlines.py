"""Drive hook budgets with a controlled monotonic clock and fixed child replies."""

import importlib
import json
from pathlib import Path
import subprocess

import pytest


@pytest.fixture
def hook(tmp_path, monkeypatch):
    tests = Path(__file__).resolve().parents[1] / "plugins/hexide-bd/tests"
    monkeypatch.syspath_prepend(str(tests))
    support = importlib.import_module("hexide_test_support")
    harness = importlib.import_module("test_hexide_close_dispatch")
    io = support.load("hexide_hook_io")
    clock = [100.0]
    monkeypatch.setattr(io, "monotonic", lambda: clock[0], raising=False)
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    phase.write_text(harness.PHASE_TOML)
    payload = json.dumps(harness.envelope(harness.BASELINE))
    return harness.close, payload, clock


@pytest.mark.parametrize(
    "durations,expected",
    [([1.0, 1.0, 0.25], [2.5, 1.5, 0.5]), ([1.0, 1.5], [2.5, 1.5])],
)
def test_child_reads_share_remaining_hook_budget(
    hook, monkeypatch, durations, expected
):
    from types import SimpleNamespace
    from hexide_test_support import load

    _, _, clock = hook
    calls, timeouts = [], []

    def runner(args, **kwargs):
        calls.append(args)
        timeouts.append(kwargs["timeout"])
        assert kwargs["env"]["ATM_IDENTITY"] == "dev"
        clock[0] += durations[len(calls) - 1]
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(subprocess, "run", runner)
    io = load("hexide_hook_io").commands(SimpleNamespace(caller="dev"))
    for index in range(len(durations)):
        io(["git" if index == 0 else "atm", "controlled"])
    assert timeouts == expected
    if len(durations) == 2:
        with pytest.raises(subprocess.TimeoutExpired):
            io(["atm", "must-not-run"])
        assert len(calls) == 2


def test_missing_id_is_not_applicable(hook, tmp_path):
    close, payload, _ = hook
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "[]", "")

    reply = json.loads(close.run(payload, tmp_path, runner))
    assert reply["result"] == "not-applicable"
    assert len(calls) == 1
    assert tuple(calls[0]) == ("bd", "show", "bo-root.task", "--json")


@pytest.mark.parametrize("status", ["hooked", "pinned"])
def test_hook_read_preserves_locked_statuses(hook, tmp_path, status):
    close, payload, _ = hook

    def runner(args, **kwargs):
        selected = (
            args[args.index("--status") + 1].split(",")
            if "--status" in args
            else [status]
        )
        rows = (
            [
                {
                    "id": "bo-root.task",
                    "metadata": {"phase": "bo"},
                    "labels": ["stage:dev"],
                    "status": status,
                    "assignee": "dev",
                }
            ]
            if status in selected
            else []
        )
        return subprocess.CompletedProcess(args, 0, json.dumps(rows), "")

    reply = json.loads(close.run(payload, tmp_path, runner))
    assert reply["result"] == "refused"
    assert reply["message"].startswith("BEAD_NOT_CLOSED:")
