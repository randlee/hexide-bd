"""Drive the shared hook read path with fixed child replies."""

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
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    phase.write_text('external_repo="."\n')
    payload = json.dumps(harness.envelope(harness.BASELINE))
    return harness.close, payload


def test_missing_id_is_not_applicable(hook, tmp_path):
    close, payload = hook
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 1, "", "no issue found")

    reply = json.loads(close.run(payload, tmp_path, runner))
    assert reply["result"] == "not-applicable"
    assert len(calls) == 1
    assert calls[0] == ("bd", "show", "bo-3", "--json")


@pytest.mark.parametrize("status", ["hooked", "pinned"])
def test_hook_read_preserves_locked_statuses(hook, tmp_path, status):
    close, payload = hook

    def runner(args, **kwargs):
        selected = (
            args[args.index("--status") + 1].split(",")
            if "--status" in args
            else [status]
        )
        rows = (
            [
                {
                    "id": "bo-3",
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
