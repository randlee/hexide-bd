"""Test each terminal task.start diagram edge with controlled inputs."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SCRIPT = Path(__file__).parents[1] / "task_start_hook_impl.py"
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location("hexide_start", SCRIPT)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)

DIAGRAM = yaml.safe_load(
    (Path(hook.__file__).parent / "diagrams/task-start.yaml").read_text()
)
EDGES = [edge for node in DIAGRAM["decisions"] for edge in node["edges"]]
NODES = {node["id"]: node for node in DIAGRAM["decisions"]}


def outcome(target):
    """Follow baseline edges from a decision to the outcome it reaches."""
    while target in NODES:
        target = next(e for e in NODES[target]["edges"] if e.get("baseline"))["to"]
    return target


def request():
    return {
        "schema_version": "1.0.0",
        "hook": "task.start",
        "team": "t",
        "phase": "bo",
        "caller": {"identity": "dev", "team": "t", "host": None},
        "custom": {},
        "request": {
            "home_dir": "/h",
            "current_dir": "/r",
            "caller_identity": "dev",
            "caller_team": "t",
            "to": None,
            "message_source": {"Inline": ""},
            "requires_ack": False,
            "task_id": "bo-3",
            "task_op": None,
            "dry_run": False,
        },
    }


@pytest.mark.parametrize("edge", EDGES, ids=lambda edge: edge["id"])
def test_terminal_edge(tmp_path, edge, monkeypatch):
    monkeypatch.setenv("ATM_IDENTITY", "previous")
    case = {**DIAGRAM["baseline"], **edge.get("given", {})}
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    if case["route"] != "no-phase-file":
        phase.write_text('phase = "bo"\n')
    bead = {
        "id": "bo-3",
        "labels": [] if case["route"] == "no-stage" else ["stage:dev"],
        "metadata": {"phase": "other" if case["route"] == "other-phase" else "bo"},
        "assignee": {"caller": "dev", "other": "someone", "none": None}[
            case["assignee"]
        ],
    }
    calls, timeouts = [], []

    def run(args, **kwargs):
        assert os.environ.get("ATM_IDENTITY") == "dev"
        calls.append(args)
        timeouts.append(kwargs["timeout"])
        if case["bead"] == "missing":
            return subprocess.CompletedProcess(args, 1, "", "no issue found")
        if case["bead"] == "read-fails":
            return subprocess.CompletedProcess(args, 1, "", "offline")
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    payload = "{}" if case["request"] == "malformed" else json.dumps(request())
    result = json.loads(hook.run(payload, tmp_path, run))
    assert os.environ["ATM_IDENTITY"] == "previous"
    target = outcome(edge["to"])
    expected = DIAGRAM["outcomes"][target]
    assert result["result"] == expected["result"]
    actions = result.get("atm-action", [])
    assert [a["command"] for a in actions] == expected.get("actions", [])
    if "actions" in expected:
        send, original = actions[0]["request"], actions[1]["request"]
        body = send["message_source"]["Inline"]
        assert send == {
            **request()["request"],
            "to": {"agent": "dev", "team": "t"},
            "message_source": {"Inline": body},
            "task_id": None,
        }
        assert body.startswith(expected["error"] + ":")
        assert original == request()["request"]
        if "remedy" in expected:
            assert expected["remedy"] in body
        if case["assignee"] == "none":
            assert "assigned to unassigned" in body
    assert all(args[:2] == ("bd", "show") for args in calls)
    assert timeouts == [2.5] * len(calls)  # hook TIMEOUT_MS = 2500


def test_missing_bd_executable_is_cache_unavailable(tmp_path):
    def runner(*args, **kwargs):
        raise FileNotFoundError("bd executable missing")

    reply = json.loads(hook.run(json.dumps(request()), tmp_path, runner))
    assert [a["command"] for a in reply["atm-action"]] == ["send", "task.start"]
    assert reply["atm-action"][0]["request"]["message_source"]["Inline"].startswith(
        "CACHE_UNAVAILABLE:"
    )


def test_phase_read_failure_is_cache_unavailable(tmp_path, monkeypatch):
    bead = {"metadata": {"phase": "bo"}, "labels": ["stage:dev"]}

    def runner(args, **kwargs):
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    def missing_phase(_path):
        raise FileNotFoundError("phase read failed")

    monkeypatch.setattr(Path, "is_file", missing_phase)
    reply = json.loads(hook.run(json.dumps(request()), tmp_path, runner))
    assert [a["command"] for a in reply["atm-action"]] == ["send", "task.start"]
    assert reply["atm-action"][0]["request"]["message_source"]["Inline"].startswith(
        "CACHE_UNAVAILABLE:"
    )


def test_malformed_request_warns_on_stderr_only(tmp_path, capsys):
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")

    payload = {"caller": {"identity": "dev"}, "team": "t"}
    result = json.loads(hook.run(json.dumps(payload), tmp_path, runner))
    assert result == {"result": "pass-through"} and not calls
    assert "REQUEST_INVALID:" in capsys.readouterr().err


def test_malformed_request_without_caller_warns_stderr(tmp_path, capsys):
    result = json.loads(hook.run("{", tmp_path))
    assert result["result"] == "pass-through"
    assert "REQUEST_INVALID:" in capsys.readouterr().err


@pytest.mark.parametrize(
    "owner, target, warn",
    [
        ("dev", "dev", False),
        ("dev", "dev@t", False),
        ("dev@t", "dev", False),
        ("other", "dev", True),
        ("other@t", "dev@t", True),
        (None, "dev", True),
    ],
)
def test_assign_compares_bead_owner_to_target_not_caller(tmp_path, owner, target, warn):
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    phase.write_text('phase = "bo"\n')
    payload = request()
    payload["hook"] = "task.assign"
    payload["caller"]["identity"] = "lead"
    payload["request"]["caller_identity"] = "lead"
    payload["request"]["to"] = {"agent": target, "team": "t"}
    bead = {
        "id": "bo-3",
        "labels": ["stage:dev"],
        "metadata": {"phase": "bo"},
        "assignee": owner,
    }
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        result = json.dumps([bead]) if args[:2] == ("bd", "show") else ""
        return subprocess.CompletedProcess(args, 0, result, "")

    result = json.loads(
        hook.run(json.dumps(payload), tmp_path, runner, hook.types.Hook.TASK_ASSIGN)
    )
    assert result["result"] == ("handled" if warn else "pass-through")
    actions = [a["command"] for a in result.get("atm-action", [])]
    assert actions == (["send", "task.assign"] if warn else [])
    assert all(call[:2] == ("bd", "show") for call in calls)
