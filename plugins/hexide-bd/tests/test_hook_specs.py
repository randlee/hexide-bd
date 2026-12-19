"""Run the released compiler stage against every Hexide hook specification."""

import json
from pathlib import Path

import pytest
from atm_bd.transaction_compiler import hook_stage

from hook_adapters import AdapterProfile, _normalise

ROOT = Path(__file__).parents[1]


def test_all_hook_spec_edges():
    profile = AdapterProfile()
    graphs, issues = hook_stage(profile, ROOT)
    assert len(graphs) == 6
    assert {graph["path"] for graph in graphs} == set(profile.hook_adapters())
    assert issues == [], json.dumps(issues, indent=2)


@pytest.mark.parametrize(
    "reply,expected",
    [
        (
            {"result": "handled", "atm-action": [{"command": "task.close"}]},
            {"result": "handled", "error": None, "actions": ["task.close"]},
        ),
        (
            {"result": "refused", "message": "FIX_EVIDENCE: invalid sha"},
            {"result": "refused", "error": "FIX_EVIDENCE", "actions": []},
        ),
        (
            {"result": "refused", "message": "CACHE_UNAVAILABLE: offline"},
            {"result": "refused", "error": "CACHE_UNAVAILABLE", "actions": []},
        ),
        (
            {"result": "pass-through", "error": "REQUEST_INVALID"},
            {"result": "pass-through", "error": "REQUEST_INVALID", "actions": []},
        ),
        (
            {"result": "action", "actions": ["bd.close"]},
            {"result": "action", "error": None, "actions": ["bd.close"]},
        ),
    ],
)
def test_hexide_adapter_normalizes_wire_replies(reply, expected):
    assert _normalise(reply) == expected


def test_profile_routes_match_and_resolve():
    import tomllib
    from atm_bd.models.route_contract import load_script
    from hexide_test_support import load

    lite = tomllib.loads(
        (ROOT.parent / "hexide-bd-lite/assets/profile.toml").read_text()
    )["routes"]
    swarm = tomllib.loads(
        (ROOT.parent / "hexide-bd-swarm/assets/profile.toml").read_text()
    )["routes"]
    assert lite == swarm
    completed = [
        row for row in lite if row["hook"] == "task.close" and row["types"] == ["_"]
    ]
    assert len(completed) == 1
    assert completed[0]["model"] == "hexide_bd.hexide_models:Close"
    assert completed[0]["script"] == "scripts/close.py"
    assert completed[0]["stages"] == [
        "stage:dev",
        "stage:fix",
        "stage:qa",
        "stage:findings-audit",
    ]
    refused = next(row for row in lite if row["types"] == ["task-refused"])
    assert refused["stages"] == []
    assert refused["script"] == "scripts/task.close.py"
    import sys
    from unittest.mock import patch

    with patch.dict(sys.modules, {"hexide_bd": sys.modules["hexide_bd_tests"]}):
        for row in lite:
            assert getattr(load("hexide_models"), row["model"].split(":")[1])
            assert callable(load_script(ROOT / "skills/hexide-bd-lite" / row["script"]))


def test_each_type_routes_to_its_script(tmp_path):
    import subprocess
    import tomllib
    import test_hexide_close_dispatch as harness

    rows = tomllib.loads(
        (ROOT.parent / "hexide-bd-lite/assets/profile.toml").read_text()
    )["routes"]
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(harness.PHASE_TOML)
    cases = [
        (row, kind, row["stages"] or ["stage:dev"])
        for row in rows
        if row["types"] != ["_"]
        for kind in row["types"]
    ]
    completed = next(row for row in rows if row["types"] == ["_"])
    cases += [
        (completed, kind, [stage])
        for kind, stage in (
            ("dev-close", "stage:dev"),
            ("fix-close", "stage:fix"),
            ("qa-close", "stage:qa"),
            ("findings-audit-close", "stage:findings-audit"),
        )
    ]
    for row, kind, stages in cases:
        payload = harness.envelope(harness.BASELINE)
        payload["hook"] = row["hook"]
        values = {"phase": "bo"}
        if kind in ("dev-close", "fix-close"):
            values["fixed"] = harness.SHA
        if kind in ("qa-close", "findings-audit-close"):
            values["findings"] = []
        payload["request"]["message_source"] = harness.template(kind, values)
        payload["request"]["task_op"] = (
            {
                "op": "close",
                "outcome": "refused" if kind == "task-refused" else "completed",
            }
            if row["hook"] == "task.close"
            else None
        )
        if row["hook"] == "task.assign":
            payload["request"]["to"] = {"agent": "dev", "team": "t"}
        calls = []

        def runner(args, **kwargs):
            calls.append(tuple(args))
            value = (
                [
                    {
                        "id": "bo-root.task",
                        "status": "closed",
                        "labels": stages,
                        "assignee": "dev",
                        "metadata": {"phase": "bo"},
                    }
                ]
                if args[0] == "bd"
                else {"bucket_counts": {"unread": 0, "pending_ack": 0}}
            )
            return subprocess.CompletedProcess(args, 0, json.dumps(value), "")

        reply = json.loads(harness.routed(json.dumps(payload), tmp_path, runner))
        assert reply["result"] == (
            "handled" if row["hook"] == "task.close" else "pass-through"
        ), (kind, reply)
        assert [c for c in calls if c[0] == "bd"] == [
            ("bd", "show", "bo-root.task", "--json")
        ]
