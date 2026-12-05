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
EDGES = [
    edge
    for node in DIAGRAM["decisions"]
    for edge in node["edges"]
    if edge["to"] in DIAGRAM["outcomes"]
]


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


@pytest.mark.parametrize("kind", ["task.start", "task.assign"])
@pytest.mark.parametrize("edge", EDGES, ids=lambda edge: edge["id"])
def test_ownership_edges_ignore_stage_and_phase_files(
    tmp_path, edge, kind, monkeypatch
):
    monkeypatch.setenv("ATM_IDENTITY", "previous")
    case = {**DIAGRAM["baseline"], **edge.get("given", {})}
    bead = {
        "id": "bo-3",
        "assignee": {"caller": "dev", "other": "someone", "none": None}[
            case["assignee"]
        ],
    }
    calls = []

    def runner(args, **kwargs):
        assert os.environ["ATM_IDENTITY"] == "dev"
        calls.append(args)
        if args[:2] == ("atm", "send"):
            return subprocess.CompletedProcess(args, 0, "", "")
        if case["bead"] != "present":
            return subprocess.CompletedProcess(
                args,
                1,
                "",
                "no issue found" if case["bead"] == "missing" else "offline",
            )
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    payload = request()
    payload["hook"] = kind
    payload["request"]["to"] = {"agent": "someone"} if kind == "task.assign" else None
    typed_hook = (
        hook.types.Hook.TASK_ASSIGN
        if kind == "task.assign"
        else hook.types.Hook.TASK_START
    )
    result = json.loads(
        hook.run(
            "{}" if case["request"] == "malformed" else json.dumps(payload),
            tmp_path,
            runner,
            typed_hook,
        )
    )
    assert os.environ["ATM_IDENTITY"] == "previous"
    expected = DIAGRAM["outcomes"][edge["to"]]
    assert result["result"] == expected["result"]
    sent = [args for args in calls if args[:2] == ("atm", "send")]
    assert bool(sent) == (edge["to"] == "warn-owner")
    if sent:
        assert sent[0][3].startswith("TASK_NOT_ASSIGNEE:")
    assert all(args[:2] in (("bd", "show"), ("atm", "send")) for args in calls)
