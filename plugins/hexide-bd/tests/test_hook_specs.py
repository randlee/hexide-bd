"""Run every declared edge against a real hook with controlled command reads."""

from contextlib import redirect_stderr
import io
import itertools
import json
from pathlib import Path
import subprocess

import pytest
import yaml
from atm_bd_types import HookReply, Status

import hook_check
import test_hexide_close_dispatch as close_harness
import test_simple_cron_diagram as cron_harness
import test_task_start_hook as start_harness

ROOT = Path(__file__).parents[1]


def _observation(reply, warnings=""):
    if warnings:
        reply = {**reply, "error": warnings.partition(":")[0]}
    return reply


def _normalise(reply):
    error = reply.get("error") or reply.get("message", "").partition(":")[0]
    return {
        "result": reply["result"],
        "error": "profile refusal" if error == "FIX_EVIDENCE" else error or None,
        "actions": reply.get(
            "actions", [a["command"] for a in reply.get("atm-action", [])]
        ),
    }


def dev(scenario, root, patch):
    warnings = io.StringIO()
    with redirect_stderr(warnings):
        reply, _ = close_harness.execute(root, scenario)
    return _observation(reply, warnings.getvalue())


def qa(scenario, root, patch):
    original = close_harness.envelope

    def envelope(values):
        payload = original(values)
        payload["request"]["message_source"]["Template"]["explicit_values"] = {
            "findings": [] if scenario["findings"] == "none" else [{"id": "p-1"}]
        }
        return payload

    record = json.loads((ROOT / "tests/fixtures/bd-show-finding.json").read_text())[0]
    record.update(
        id="p-1", status="closed" if scenario["findings"] == "closed" else "open"
    )
    if scenario["findings"] == "not-poured":
        record["labels"].remove("stage:finding")
    patch.setattr(close_harness, "envelope", envelope)
    stage = {"dev-fix": "dev", "findings-audit": "findings-audit"}.get(
        scenario["route"], "qa"
    )
    if stage == "dev":  # Check the QA hook's scope, as in test_qa_close_diagram.
        patch.setattr(
            close_harness.close.dev, "handle", lambda *args: HookReply.not_applicable()
        )
    reply, _ = close_harness.execute(
        root, scenario, stage=stage, finding_records=[record]
    )
    return reply


def start(scenario, root, patch):
    phase = root / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    if scenario["route"] != "no-phase-file":
        phase.write_text('phase = "bo"\n')
    bead = {
        "id": "bo-3",
        "labels": [] if scenario["route"] == "no-stage" else ["stage:dev"],
        "metadata": {"phase": "other" if scenario["route"] == "other-phase" else "bo"},
        "assignee": {"caller": "dev", "other": "someone", "none": None}[
            scenario["assignee"]
        ],
    }

    def runner(args, **kwargs):
        assert args[:2] == ("bd", "show")
        assert kwargs["env"]["ATM_IDENTITY"] == "dev"
        if scenario["bead"] in ("missing", "read-fails"):
            return subprocess.CompletedProcess(
                args,
                1,
                "",
                "no issue found" if scenario["bead"] == "missing" else "offline",
            )
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    raw = (
        "{}"
        if scenario["request"] == "malformed"
        else json.dumps(start_harness.request())
    )
    warnings = io.StringIO()
    with redirect_stderr(warnings):
        reply = json.loads(start_harness.hook.run(raw, root, runner))
    return _observation(reply, warnings.getvalue())


def cron(scenario, root, patch):
    work = cron_harness.row(
        "work", blockers=("blocker",) if scenario["ready"] == "not-ready" else ()
    )
    rows = [work]
    parent = scenario["parent"]
    if parent != "no-child":
        rows += [
            cron_harness.row(
                "parent",
                Status.IN_PROGRESS,
                blockers=("blocker",) if parent == "blocked" else (),
                assignee=None,
                issue_type="bug" if parent == "not-closable" else "epic",
            ),
            cron_harness.row(
                "child",
                Status.OPEN if parent == "open-child" else Status.CLOSED,
                "parent",
                assignee=None,
            ),
        ]
    cache = cron_harness.FakeCache(
        [] if scenario["phase"] == "other" else rows,
        fail=scenario["cache"] == "read-fails",
    )
    tasks = (
        [
            {"task_id": f"existing-{n}", "assignee": "dev", "state": "active"}
            for n in range(2)
        ]
        if scenario["load"] == "at-cap"
        else []
    )
    patch.setattr(cron_harness, "ACTIVE_READER", [None])
    read = cache.reader(
        lambda *args: (
            {"members": [{"name": "dev", "extra": {}}]}
            if args[1] == "members"
            else tasks
        )
    )

    def runner(args, **kwargs):
        assert args[0] in ("bd", "atm")
        return subprocess.CompletedProcess(args, 0, json.dumps(read(*args)), "")

    patch.setattr(subprocess, "run", runner)
    patch.setattr(cron_harness.cron.time, "monotonic", lambda: 100.0)
    try:
        reply = cron_harness.cron.run(
            {"phase": "p", "team": "t", "caller": {"identity": "lead"}}
        )
    except SystemExit as error:
        return {
            "result": "none"
            if error.code == 1 and scenario["cache"] == "read-fails"
            else f"exit:{error.code}"
        }
    if scenario["cache"] == "read-fails":
        return {"result": "missing failure"}
    if cache.closes:
        return {"result": "action", "actions": ["bd.close"]}
    if any(a["command"] == "task.assign" for a in reply.get("atm-action", [])):
        return {"result": "action", "actions": ["task.assign"]}
    return {"result": "none"}


ADAPTERS = {"dev-fix-close": dev, "qa-close": qa, "task-start": start, "cron": cron}


@pytest.mark.parametrize(
    "path", sorted((ROOT / "diagrams").glob("*.yaml")), ids=lambda p: p.stem
)
def test_all_hook_spec_edges(path, tmp_path, monkeypatch):
    spec = yaml.safe_load(path.read_text())
    sequence = itertools.count()

    def run(scenario):
        case = tmp_path / str(next(sequence))
        case.mkdir()
        with monkeypatch.context() as patch:
            patch.chdir(case)
            return _normalise(ADAPTERS[path.stem](scenario, case, patch))

    results = hook_check.check(spec, run)
    assert len(results) == len(hook_check.edges(spec))
    assert all(r["ok"] for r in results), json.dumps(
        [r for r in results if not r["ok"]], indent=2
    )
    assert "color=red" not in hook_check.dot(spec, results)


def controlled_spec():
    return {
        "hook": "controlled",
        "start": "gate",
        "inputs": {"value": {"values": ["good", "bad"]}},
        "baseline": {"value": "good"},
        "decisions": [
            {
                "id": "gate",
                "ask": "value?",
                "edges": [
                    {"id": "good", "baseline": True, "to": "accept"},
                    {"id": "bad", "given": {"value": "bad"}, "to": "accept"},
                ],
            }
        ],
        "outcomes": {"accept": {"result": "handled"}},
    }


def test_forced_bad_edge_is_red():
    spec = controlled_spec()
    results = hook_check.check(
        spec, lambda s: {"result": "refused" if s["value"] == "bad" else "handled"}
    )
    assert [r["ok"] for r in results] == [True, False]
    graph = hook_check.dot(spec, results)
    assert "color=red" in next(
        line for line in graph.splitlines() if 'id="bad"' in line
    )
    assert "color=red" not in next(
        line for line in graph.splitlines() if 'id="good"' in line
    )


@pytest.mark.parametrize(
    "case,code",
    [
        ("value", "SPEC_VALUE"),
        ("target", "SPEC_TARGET"),
        ("unreachable", "SPEC_UNREACHABLE"),
        ("conflict", "SPEC_CONFLICT"),
    ],
)
def test_invalid_specs_refuse_with_remedy(case, code):
    spec = controlled_spec()
    gate = spec["decisions"][0]
    if case == "value":
        gate["edges"][1]["given"]["value"] = "unknown"
    elif case == "target":
        gate["edges"][1]["to"] = "unknown"
    elif case == "unreachable":
        spec["start"] = "accept"
    else:
        gate["edges"][1]["to"] = "child"
        spec["decisions"].append(
            {
                "id": "child",
                "ask": "value?",
                "edges": [
                    {
                        "id": "child.good",
                        "baseline": True,
                        "given": {"value": "good"},
                        "to": "accept",
                    }
                ],
            }
        )
    results = hook_check.check(spec, lambda s: {"result": "handled"})
    refused = [r for r in results if not r["ok"]]
    assert refused
    assert any(f"{code}: " in r["actual"] for r in refused)
    assert "color=red" in hook_check.dot(spec, results)


@pytest.mark.parametrize("command", ["run", "call", "check_output", "system"])
def test_adapter_processes_refuse_before_execution(command):
    import os

    def run(scenario):
        if command == "system":
            os.system("bd show controlled")
        else:
            getattr(subprocess, command)(["bd", "show", "controlled"])
        raise AssertionError("process guard did not refuse")

    results = hook_check.check(controlled_spec(), run)
    assert all(not r["ok"] and "ADAPTER_COMMAND:" in r["actual"] for r in results)


@pytest.mark.parametrize(
    "outcome,reply",
    [
        (
            {"result": "handled", "error": "CONTROLLED"},
            {"result": "handled", "message": "CONTROLLED: raw wire reply"},
        ),
        (
            {"result": "handled", "actions": ["task.close"]},
            {"result": "handled", "atm-action": [{"command": "task.close"}]},
        ),
        (
            {"result": "handled", "error": "profile refusal"},
            {"result": "handled", "error": "UNRELATED"},
        ),
    ],
)
def test_checker_requires_normalized_adapter_fields(outcome, reply):
    spec = controlled_spec()
    spec["outcomes"]["accept"] = outcome
    results = hook_check.check(spec, lambda scenario: reply)
    assert all(not result["ok"] for result in results)


@pytest.mark.parametrize(
    "reply,expected",
    [
        (
            {"result": "handled", "atm-action": [{"command": "task.close"}]},
            {"result": "handled", "error": None, "actions": ["task.close"]},
        ),
        (
            {"result": "refused", "message": "FIX_EVIDENCE: invalid sha"},
            {"result": "refused", "error": "profile refusal", "actions": []},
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
