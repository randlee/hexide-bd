"""Cross-hook cases for every hook that follows diagrams/hook-strategy.md."""

import json
import subprocess
from pathlib import Path

import pytest
import yaml
from hexide_test_support import load

import test_hexide_close_dispatch as close_harness
from test_task_start_hook import request

# task.close (dev/fix and QA: two hooks, one ATM entry point) is checked by close_call below.
HOOKS = {
    "task.start": load("task_start_hook_impl"),
    "task.assign": load("task_assign_hook_impl"),
}
NAMES = load("hexide_names")
PROFILES = {"hexide": "hexide-bd-lite", "other-profile": "atm-bd-lite"}
BASELINE = {"phase": "hexide", "request": "typed", "bead": "present", "route": "phase"}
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


def diagram(name):
    """The hook's diagram: its edges and a resolver to each edge's outcome."""
    spec = yaml.safe_load(
        (
            Path(HOOKS[name].__file__).parent
            / f"diagrams/{name.replace('.', '-')}.yaml"
        ).read_text()
    )
    nodes = {node["id"]: node for node in spec["decisions"]}

    def outcome(target):
        while target in nodes:
            target = next(e for e in nodes[target]["edges"] if e.get("baseline"))
            target = target["to"]
        return spec["outcomes"][target]

    return spec, [e for n in spec["decisions"] for e in n["edges"]], outcome


def call(name, root, case, party="dev@sc-compose", assignee="dev", task="bo-3"):
    """Run one hook in `root`; `party` is the caller (start) or target (assign)."""
    if case["phase"] in PROFILES:
        phase = root / ".atm-bd/phase-bo.toml"
        phase.parent.mkdir()
        profile = PROFILES[case["phase"]]
        phase.write_text(f'phase = "bo"\n[plugin]\nprofile = "{profile}"\n')
    identity, _, team = party.partition("@")
    payload = request()
    payload.update(hook=name, team="sc-compose")
    who = (identity, team) if name == "task.start" else ("lead", "sc-compose")
    payload["caller"].update(identity=who[0], team=who[1])
    payload["request"].update(caller_identity=who[0], caller_team=who[1])
    payload["request"]["task_id"] = None if case["request"] == "untyped" else task
    if name == "task.assign":
        payload["request"]["to"] = {"agent": identity, "team": team}
    bead = {
        "id": task,
        "labels": [] if case["route"] == "no-stage" else ["stage:dev"],
        "metadata": {"phase": "other" if case["route"] == "other-phase" else "bo"},
        "assignee": assignee,
    }
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        if case["bead"] == "missing":
            return subprocess.CompletedProcess(args, 0, "[]", "")
        if case["bead"] == "read-fails":
            return subprocess.CompletedProcess(args, 1, "", "offline")
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    reply = json.loads(HOOKS[name].run(json.dumps(payload), root, runner))
    assert all(
        args
        == (
            "bd",
            "list",
            "--id",
            task,
            "--status",
            "open,in_progress,hooked,blocked,deferred,pinned,closed",
            "-n",
            "0",
            "--json",
        )
        for args in calls
    )
    assert len(calls) <= 1
    return reply, calls


def edge_case(name, edge, root):
    """Drive one diagram edge; return the reply, the expected outcome and calls."""
    spec, _, outcome = diagram(name)
    case = {**spec["baseline"], **edge.get("given", {})}
    owner = {"other": "someone", "none": None}.get(case["assignee"], "dev")
    reply, calls = call(name, root, case, assignee=owner)
    return reply, outcome(edge["to"]), case, calls


@pytest.mark.parametrize("name", HOOKS)
@pytest.mark.parametrize(
    "given, result, error",
    [
        ({"phase": "other-profile"}, "not-applicable", ""),
        ({"phase": "missing"}, "not-applicable", ""),
        ({"request": "untyped"}, "not-applicable", ""),
        ({"route": "other-phase"}, "not-applicable", ""),
        ({"bead": "read-fails"}, "refused", "CACHE_UNAVAILABLE"),
    ],
)
def test_shared_gates(tmp_path, name, given, result, error, capsys):
    reply, _ = call(name, tmp_path, {**BASELINE, **given})
    assert reply["result"] == result
    assert reply.get("message", "").partition(":")[0] == error
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("name", HOOKS)
def test_non_bead_task_is_not_applicable(tmp_path, name):
    case = {**BASELINE, "bead": "missing"}
    reply, calls = call(name, tmp_path, case, task="clean up x")
    assert reply == {"result": "not-applicable"} and len(calls) == 1


@pytest.mark.parametrize("name", HOOKS)
@pytest.mark.parametrize("assignee, party, result", TABLE)
def test_name_table(tmp_path, name, assignee, party, result):
    if name == "task.assign" and not party.endswith("@sc-compose"):
        # atm-bd#449: the target's team never arrives, so it is the hook team.
        party = party.partition("@")[0] + "@sc-compose"
        result = NAMES.same_agent(assignee, *party.split("@"), "sc-compose")
        result = "pass-through" if result else "refused"
    reply, _ = call(name, tmp_path, BASELINE, party, assignee)
    assert reply["result"] == result
    if result == "refused":
        assert reply["message"].startswith("TASK_NOT_ASSIGNEE:")


@pytest.mark.parametrize("assignee, party, result", TABLE)
def test_same_agent(assignee, party, result):
    identity, team = party.split("@")
    same = NAMES.same_agent(assignee, identity, team, "sc-compose")
    assert same == (result == "pass-through")


@pytest.mark.parametrize(
    "name, edge",
    [(name, edge) for name in HOOKS for edge in diagram(name)[1]],
    ids=lambda value: value if isinstance(value, str) else value["id"],
)
def test_terminal_edge(tmp_path, name, edge, capsys):
    reply, expected, case, calls = edge_case(name, edge, tmp_path)
    assert reply["result"] == expected["result"]
    assert reply.get("message", "").partition(":")[0] == expected.get("error", "")
    assert expected.get("remedy", "") in reply.get("message", "")
    gated = case["phase"] != "hexide" or case["request"] == "untyped"
    assert len(calls) == (0 if gated else 1)
    assert capsys.readouterr().err == ""


def close_call(root, party="dev@sc-compose", assignee="dev", stage="dev", **case):
    """Run the task.close hook (dev/fix or QA); the checked party is the caller."""
    case = {"status": "open", "bead": "present", "route": "phase", **case}
    phase = root / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    if case.get("phase", "hexide") != "missing":
        phase.write_text(close_harness.PROFILES[case.get("phase", "hexide")])
    identity, _, team = party.partition("@")
    payload = close_harness.envelope({"request": "completed"})
    payload.update(team="sc-compose")
    payload["caller"].update(identity=identity, team=team)
    payload["request"].update(caller_identity=identity, caller_team=team)
    values = payload["request"]["message_source"]["Template"]["explicit_values"]
    values.update({"findings": []} if stage == "qa" else {})
    values.update(case.get("values", {}))
    bead = {
        "id": "bo-3",
        "status": case["status"],
        "labels": [f"stage:{stage}"],
        "metadata": {"phase": "other" if case["route"] == "other-phase" else "bo"},
        "assignee": assignee,
    }
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        if args[0] == "bd" and case["bead"] != "present":
            if case["bead"] == "missing":
                return subprocess.CompletedProcess(args, 0, "[]", "")
            return subprocess.CompletedProcess(args, 1, "", "offline")
        if args[0] == "atm":
            counts = {"unread": 0, "pending_ack": 0}
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"bucket_counts": counts}), ""
            )
        out = json.dumps([bead]) if args[0] == "bd" else ""
        return subprocess.CompletedProcess(args, 0, out, "")

    if case.get("request") == "untyped":
        payload["request"]["task_id"] = None
        payload["request"].pop("task_op")
    stdin = json.dumps(payload)
    return json.loads(close_harness.close.run(stdin, root, runner)), calls


@pytest.mark.parametrize("stage", ["dev", "qa"])
@pytest.mark.parametrize("assignee, party, same", TABLE)
def test_close_name_table(tmp_path, assignee, party, same, stage):
    """An open bead refuses only its own assignee (caller checked by same_agent)."""
    reply, _ = close_call(tmp_path, party, assignee, stage)
    if same == "pass-through":
        assert reply["message"].startswith("BEAD_NOT_CLOSED:")
    else:
        assert reply["result"] == "handled"


@pytest.mark.parametrize("stage", ["dev", "qa"])
def test_close_reads_callers_own_team_inbox(tmp_path, stage):
    _, calls = close_call(tmp_path, "comp@hermes", None, stage, status="closed")
    assert ("atm", "list", "comp@hermes", "--json", "--limit", "1") in calls


@pytest.mark.parametrize("stage", ["dev", "qa"])
@pytest.mark.parametrize(
    "case, result, error",
    [
        ({"phase": "other-profile"}, "not-applicable", ""),
        ({"phase": "missing"}, "not-applicable", ""),
        ({"request": "untyped"}, "not-applicable", ""),
        ({"route": "other-phase"}, "not-applicable", ""),
        ({"bead": "missing"}, "not-applicable", ""),
        ({"bead": "read-fails"}, "refused", "CACHE_UNAVAILABLE"),
    ],
)
def test_close_shared_cases(tmp_path, case, result, error, stage):
    reply, _ = close_call(tmp_path, stage=stage, **case)
    assert reply["result"] == result
    assert reply.get("message", "").partition(":")[0] == error


@pytest.mark.parametrize(
    "values, result, reads_bd",
    [
        ({}, "handled", True),
        ({"certify": ""}, "handled", True),
        ({"certify": close_harness.CERTIFIED}, "handled", False),
        *[
            ({"certify": invalid}, "refused", False)
            for invalid in (
                None,
                False,
                0,
                True,
                12,
                "bead bo-3 is closed",
                "I certify bo-3 is complete",
                "I certify bead bo-9 is closed",
                close_harness.CERTIFIED + " ",
                " " + close_harness.CERTIFIED,
                close_harness.CERTIFIED + " at " + close_harness.SHA,
                {"claim": close_harness.CERTIFIED},
                [close_harness.CERTIFIED],
            )
        ],
    ],
)
@pytest.mark.parametrize("stage", ["dev", "qa"])
def test_close_self_certify(tmp_path, values, result, reads_bd, stage):
    """Exact bead-closed acknowledgement, evidence and inbox, with no bd call."""
    values = dict(values)
    if stage == "dev":
        values["fixed"] = close_harness.SHA
    reply, calls = close_call(tmp_path, stage=stage, status="closed", values=values)
    assert reply["result"] == result
    assert any(c[0] == "bd" for c in calls) == reads_bd
    if values.get("certify") == close_harness.CERTIFIED and stage == "dev":
        assert any(c[0] == "git" for c in calls)
    if result == "refused":
        assert reply["message"].startswith("REQUEST_INVALID:")
        assert f"cause={close_harness.CERTIFIED}." in reply["message"]
