"""Cross-hook ownership and inbox contracts after native routing."""

import json
import subprocess
from types import SimpleNamespace

import pytest
import test_hexide_close_dispatch as close_harness
import yaml
from atm_bd_types import same_agent
from hexide_test_support import ROOT
from test_task_start_hook import request

HOOKS = {
    name: SimpleNamespace(
        run=close_harness.routed, __file__=str(ROOT / (module + ".py"))
    )
    for name, module in (
        ("task.start", "task_start_hook_impl"),
        ("task.assign", "task_assign_hook_impl"),
    )
}
BASELINE = {"assignee": "caller"}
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
    spec = yaml.safe_load(
        (ROOT / f"diagrams/{name.replace('.', '-')}.yaml").read_text()
    )
    nodes = {n["id"]: n for n in spec["decisions"]}

    def outcome(target):
        while target in nodes:
            target = next(e for e in nodes[target]["edges"] if e.get("baseline"))["to"]
        return spec["outcomes"][target]

    return spec, [e for n in nodes.values() for e in n["edges"]], outcome


def call(name, root, case, party="dev@sc-compose", assignee="dev", task="bo-root.task"):
    phase = root / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir(exist_ok=True)
    phase.write_text(close_harness.PHASE_TOML)
    identity, _, team = party.partition("@")
    payload = request()
    who = (identity, team) if name == "task.start" else ("lead", "sc-compose")
    payload.update(hook=name, team="sc-compose")
    payload["caller"].update(identity=who[0], team=who[1])
    payload["request"].update(caller_identity=who[0], caller_team=who[1], task_id=task)
    payload["request"]["message_source"] = close_harness.template(
        "task-start" if name == "task.start" else "dev-assignment", {"phase": "bo"}
    )
    if name == "task.assign":
        payload["request"]["to"] = {"agent": identity, "team": team}
    bead = {
        "id": task,
        "status": case.get("bead", "open"),
        "dependencies": [{"dependency_type": "blocks", "status": "open"}]
        if case.get("blockers") == "open"
        else [],
        "labels": ["stage:dev"],
        "metadata": {"phase": "bo"},
        "assignee": assignee,
    }
    calls = []

    def runner(args, **kwargs):
        calls.append(tuple(args))
        if "read-fails" in case.values():
            return subprocess.CompletedProcess(args, 1, "", "bd down")
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    reply = json.loads(close_harness.routed(json.dumps(payload), root, runner))
    assert calls == [("bd", "show", task, "--json")]
    return reply, calls


def edge_case(name, edge, root):
    spec, _, outcome = diagram(name)
    case = {**spec["baseline"], **edge.get("given", {})}
    owner = {"other": "someone", "none": None}.get(case["assignee"], "dev")
    reply, calls = call(name, root, case, assignee=owner)
    return reply, outcome(edge["to"]), case, calls


@pytest.mark.parametrize("name", HOOKS)
@pytest.mark.parametrize("assignee,party,result", TABLE)
def test_name_table(tmp_path, name, assignee, party, result):
    reply, _ = call(name, tmp_path, BASELINE, party, assignee)
    assert reply["result"] == result
    if result == "refused":
        assert reply["message"].startswith("TASK_NOT_ASSIGNEE:")


@pytest.mark.parametrize("assignee,party,result", TABLE)
def test_same_agent(assignee, party, result):
    assert same_agent(assignee, *party.split("@"), "sc-compose") == (
        result == "pass-through"
    )


@pytest.mark.parametrize(
    "name,edge",
    [(name, edge) for name in HOOKS for edge in diagram(name)[1]],
    ids=lambda v: v if isinstance(v, str) else v["id"],
)
def test_terminal_edge(tmp_path, name, edge, capsys):
    reply, expected, _, _ = edge_case(name, edge, tmp_path)
    assert reply["result"] == expected["result"]
    assert reply.get("message", "").partition(":")[0] == expected.get("error", "")
    assert expected.get("remedy", "") in reply.get("message", "")
    assert capsys.readouterr().err == ""


def close_call(root, party="dev@sc-compose", assignee="dev", stage="dev", **case):
    root.joinpath(".atm-bd").mkdir(exist_ok=True)
    (root / ".atm-bd/phase-bo.toml").write_text(close_harness.PHASE_TOML)
    identity, _, team = party.partition("@")
    payload = close_harness.envelope({"request": "completed", "route": stage})
    payload.update(team="sc-compose")
    payload["caller"].update(identity=identity, team=team)
    payload["request"].update(caller_identity=identity, caller_team=team)
    payload["request"]["message_source"]["Template"]["explicit_values"].update(
        case.get("values", {})
    )
    bead = {
        "id": "bo-root.task",
        "status": case.get("status", "open"),
        "labels": [f"stage:{stage}"],
        "assignee": assignee,
        "metadata": {"phase": "bo"},
    }
    calls = []

    def runner(args, **kwargs):
        calls.append(tuple(args))
        out = (
            json.dumps([bead])
            if args[0] == "bd"
            else json.dumps({"bucket_counts": {"unread": 0, "pending_ack": 0}})
            if args[0] == "atm"
            else ""
        )
        return subprocess.CompletedProcess(args, 0, out, "")

    return json.loads(close_harness.routed(json.dumps(payload), root, runner)), calls


@pytest.mark.parametrize("stage", ["dev", "qa"])
@pytest.mark.parametrize("assignee,party,same", TABLE)
def test_close_name_table(tmp_path, assignee, party, same, stage):
    reply, _ = close_call(tmp_path, party, assignee, stage)
    if same == "pass-through":
        assert reply["message"].startswith("BEAD_NOT_CLOSED:")
    else:
        assert reply["result"] == "handled"


@pytest.mark.parametrize("stage", ["dev", "qa"])
def test_close_reads_callers_own_team_inbox(tmp_path, stage):
    _, calls = close_call(tmp_path, "comp@hermes", None, stage, status="closed")
    assert ("atm", "list", "comp@hermes", "--json", "--limit", "1") in calls


@pytest.mark.parametrize("name", ["task.assign", "task.start", "task.close"])
def test_untemplated_operations_are_not_applicable(tmp_path, name):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(close_harness.PHASE_TOML)
    payload = request()
    payload["hook"] = name
    payload["request"]["message_source"] = {"Inline": "manual operation"}
    if name == "task.close":
        payload["request"]["task_op"] = {"op": "close", "outcome": "completed"}

    def forbidden(*args, **kwargs):
        pytest.fail("untemplated operation performed a profile command")

    assert json.loads(
        close_harness.routed(json.dumps(payload), tmp_path, forbidden)
    ) == {"result": "not-applicable"}
