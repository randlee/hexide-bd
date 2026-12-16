"""Test each terminal task.start diagram edge with controlled inputs."""

import json
import subprocess
from pathlib import Path

import pytest
import yaml
from hexide_test_support import load

hook = load("task_start_hook_impl")
assign = load("task_assign_hook_impl")
names = load("hexide_names")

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


def bead(assignee="dev", route="phase"):
    return {
        "id": "bo-3",
        "labels": [] if route == "no-stage" else ["stage:dev"],
        "metadata": {"phase": "other" if route == "other-phase" else "bo"},
        "assignee": assignee,
    }


def start(tmp_path, payload, read, phase_file=True):
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    if phase_file:
        phase.write_text('phase = "bo"\n')
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        return read(args)

    reply = json.loads(hook.run(payload, tmp_path, runner))
    assert all(args == ("bd", "show", "bo-3", "--json") for args in calls)
    return reply, calls


@pytest.mark.parametrize("edge", EDGES, ids=lambda edge: edge["id"])
def test_terminal_edge(tmp_path, edge, capsys):
    case = {**DIAGRAM["baseline"], **edge.get("given", {})}
    owner = {"caller": "dev", "other": "someone", "none": None}[case["assignee"]]
    code, out, err = {
        "missing": (1, "", "no issue found"),
        "read-fails": (1, "", "offline"),
    }.get(case["bead"], (0, json.dumps([bead(owner, case["route"])]), ""))

    def read(args):
        return subprocess.CompletedProcess(args, code, out, err)

    payload = "{}" if case["request"] == "malformed" else json.dumps(request())
    reply, calls = start(tmp_path, payload, read, case["route"] != "no-phase-file")
    expected = DIAGRAM["outcomes"][outcome(edge["to"])]
    assert reply["result"] == expected["result"]
    assert reply.get("message", "").partition(":")[0] == expected.get("error", "")
    assert expected.get("remedy", "") in reply.get("message", "")
    assert len(calls) == (0 if case["request"] == "malformed" else 1)
    assert capsys.readouterr().err == ""


TABLE = [
    ("comp", "comp@sc-compose", "pass-through"),
    ("comp@sc-compose", "comp@sc-compose", "pass-through"),
    ("comp@hermes", "comp@hermes", "pass-through"),
    ("comp", "comp@hermes", "refused"),
    ("comp@sc-compose", "comp@hermes", "refused"),
    ("comp@hermes", "comp@sc-compose", "refused"),
    ("comp", "other@sc-compose", "refused"),
    (None, "comp@sc-compose", "refused"),
]


@pytest.mark.parametrize("assignee, caller, result", TABLE)
def test_same_agent(assignee, caller, result):
    identity, team = caller.split("@")
    same = names.same_agent(assignee, identity, team, "sc-compose")
    assert same == (result == "pass-through")


@pytest.mark.parametrize("assignee, caller, result", TABLE)
def test_assignee_matches_name_and_team(tmp_path, assignee, caller, result):
    identity, team = caller.split("@")
    payload = request()
    payload["team"] = "sc-compose"
    payload["caller"].update(identity=identity, team=team)
    payload["request"].update(caller_identity=identity, caller_team=team)

    def read(args):
        return subprocess.CompletedProcess(args, 0, json.dumps([bead(assignee)]), "")

    reply, _ = start(tmp_path, json.dumps(payload), read)
    assert reply["result"] == result
    if result == "refused":
        assert reply["message"].startswith("TASK_NOT_ASSIGNEE:")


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
def test_assign_compares_bead_owner_to_target_not_caller(
    tmp_path, capsys, owner, target, warn
):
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

    result = json.loads(assign.run(json.dumps(payload), tmp_path, runner))
    assert result == {"result": "pass-through"} and "atm-action" not in result
    assert ("TASK_NOT_ASSIGNEE:" in capsys.readouterr().err) == warn
    assert all(call[:2] == ("bd", "show") for call in calls)
