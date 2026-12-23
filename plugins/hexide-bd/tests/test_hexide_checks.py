"""The hook checks, through atm-bd's real router with a controlled bd (Rand 18 Dec)."""

import json
import subprocess
import sys

import pytest
from atm_bd import plugins, routes
from hexide_test_support import ROOT, load

checks = load("hexide_checks")
TASK, FINDING = "hxd-phase-d.7", "hxd-phase-d.9"
SHA = "a" * 40


class FakeBd:
    beads, calls = {}, []

    def __init__(self, cwd, deadline):
        assert deadline == checks.DEADLINE

    def show(self, ids):
        FakeBd.calls.append(list(ids))
        return [FakeBd.beads[i] for i in ids if i in FakeBd.beads]


def bead(status="open", assignee="senary", blocker=None, ident=TASK):
    deps = (
        [{"id": "b", "dependency_type": "blocks", "status": blocker}] if blocker else []
    )
    return {
        "id": ident,
        "status": status,
        "assignee": assignee,
        "labels": ["stage:dev"],
        "metadata": {"phase": "d"},
        "parent": "hxd-phase-d",
        "dependencies": deps,
    }


def request(hook, op, outcome=None, kind="dev-close", values=None, assignee=None):
    from atm_bd_types import HookRequest

    raw = list(f"---\nname: t\nmetadata:\n  type: {kind}\n---\nhi".encode())
    task_op = (
        {"task_op": {"op": op, **({"outcome": outcome} if outcome else {})}}
        if op
        else {}
    )
    return HookRequest.parse(
        json.dumps(
            {
                "schema_version": "1.0.0",
                "hook": hook,
                "team": "hexide-bd",
                "phase": "d",
                "caller": {"identity": "senary", "team": "hexide-bd", "host": None},
                "custom": {},
                "request": {
                    "home_dir": "/h",
                    "current_dir": "/r",
                    "caller_identity": "senary",
                    "caller_team": "hexide-bd",
                    "to": assignee and {"agent": assignee, "team": "hexide-bd"},
                    "message_source": {
                        "Template": {
                            "canonical_template_path": "t.j2",
                            "canonical_template_root": ".",
                            "raw_file_bytes": raw,
                            "var_file_values": {},
                            "explicit_values": {
                                "phase": "d",
                                **({"fixed": SHA} if kind == "dev-close" else {}),
                                **(values or {}),
                            },
                            "environment_values": {},
                        }
                    },
                    "requires_ack": False,
                    "task_id": TASK,
                    **task_op,
                    "dry_run": False,
                },
            }
        )
    )


@pytest.fixture
def route(tmp_path, monkeypatch):
    io = load("hexide_hook_io")
    monkeypatch.setattr(io, "monotonic", lambda: 0.0)
    monkeypatch.setattr(io, "DEADLINE", 1.4)
    monkeypatch.setattr(checks, "DEADLINE", io.DEADLINE)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-d.toml").write_text(
        'phase = "d"\nroot = "hxd-phase-d"\n[plugin]\nprofile = "hexide-bd-lite"\n'
    )
    monkeypatch.setattr(
        plugins, "profile_root", lambda name: ROOT.parent / "hexide-bd-lite/assets"
    )
    monkeypatch.setitem(sys.modules, "hexide_bd", sys.modules["hexide_bd_tests"])
    monkeypatch.setitem(sys.modules, "hexide_bd.hexide_checks", checks)

    monkeypatch.setattr(checks, "Bd", FakeBd)
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda args, **kw: subprocess.CompletedProcess(
            args, 0, json.dumps({"bucket_counts": {"unread": 0, "pending_ack": 0}}), ""
        ),
    )
    monkeypatch.chdir(tmp_path)

    def run(req, hook, beads):
        FakeBd.beads, FakeBd.calls = {b["id"]: b for b in beads}, []
        reply = routes.route(req, hook, tmp_path)
        assert len(FakeBd.calls) == 1  # one bd show, nothing else
        return reply

    run.repo = tmp_path
    return run


def outcome(reply):
    text = reply.to_json(None) if hasattr(reply, "to_json") else str(reply)
    return text


@pytest.mark.parametrize(
    ("status", "expected"), [("closed", "handled"), ("in_progress", "BEAD_NOT_CLOSED")]
)
def test_close_completed_needs_bead_closed(route, status, expected):
    assert expected in outcome(
        route(request("task.close", "close", "completed"), "task.close", [bead(status)])
    )


@pytest.mark.parametrize("result", ["refused", "cancelled"])
@pytest.mark.parametrize(
    ("status", "expected"), [("open", "handled"), ("in_progress", "BEAD_STILL_CLAIMED")]
)
def test_close_refused_needs_bead_open(route, result, status, expected):
    assert expected in outcome(
        route(request("task.close", "close", result), "task.close", [bead(status)])
    )


@pytest.mark.parametrize(
    ("beads", "expected"),
    [
        (
            [
                bead("closed"),
                {**bead("open", ident=FINDING), "labels": ["stage:finding"]},
            ],
            "handled",
        ),
        ([bead("closed")], "FINDINGS_NOT_POURED"),
        ([bead("closed"), bead("open", ident=FINDING)], "FINDINGS_NOT_POURED"),
        (
            [bead("closed"), {**bead("open", ident=FINDING), "labels": None}],
            "FINDINGS_NOT_POURED",
        ),
    ],
)
def test_qa_close_needs_findings_poured(route, beads, expected):
    req = request(
        "task.close", "close", "completed", "qa-close", {"findings": [{"id": FINDING}]}
    )
    assert expected in outcome(route(req, "task.close", beads))


def test_qa_refusal_names_only_missing_or_mislabelled_findings(route):
    wrong, absent = "hxd-phase-d.10", "hxd-phase-d.11"
    ids = [FINDING, wrong, absent]
    req = request(
        "task.close",
        "close",
        "completed",
        "qa-close",
        {"findings": [{"id": ident} for ident in ids]},
    )
    reply = outcome(
        route(
            req,
            "task.close",
            [
                bead("closed"),
                {**bead("open", ident=FINDING), "labels": ["stage:finding"]},
                bead("open", ident=wrong),
            ],
        )
    )
    assert "FINDINGS_NOT_POURED" in reply
    assert wrong in reply and absent in reply
    assert FINDING not in reply
    assert FakeBd.calls == [[TASK, *ids]]


@pytest.mark.parametrize(
    ("hook", "op", "kind", "result"),
    [
        ("task.assign", None, "dev-assignment", None),
        ("task.start", "start", "task-start", None),
        ("task.close", "close", "dev-close", "completed"),
    ],
)
def test_read_failure_matches_hook_policy(route, monkeypatch, hook, op, kind, result):
    def failed_read(self, ids):
        FakeBd.calls.append(list(ids))
        raise RuntimeError("controlled read failure")

    monkeypatch.setattr(FakeBd, "show", failed_read)
    reply = outcome(route(request(hook, op, result, kind, assignee="senary"), hook, []))
    if hook in ("task.start", "task.assign"):
        assert "pass-through" in reply
    else:
        assert "CACHE_UNAVAILABLE" in reply and "controlled read failure" in reply
    assert FakeBd.calls == [[TASK]]


@pytest.mark.parametrize(
    ("assignee", "expected"),
    [
        ("senary", "pass-through"),
        ("hexad", "TASK_NOT_ASSIGNEE"),
        (None, "TASK_NOT_ASSIGNEE"),
    ],
)
def test_start_needs_caller_assignee(route, assignee, expected):
    assert expected in outcome(
        route(
            request("task.start", "start", kind="task-start"),
            "task.start",
            [bead("in_progress", assignee)],
        )
    )


@pytest.mark.parametrize(
    ("state", "expected"),
    [
        ({}, "pass-through"),
        ({"assignee": "hexad"}, "TASK_NOT_ASSIGNEE"),
        ({"status": "closed"}, "BEAD_NOT_READY"),
        ({"blocker": "open"}, "BEAD_NOT_READY"),
        ({"blocker": "closed"}, "pass-through"),
    ],
)
def test_assign_needs_ready_bead_for_target(route, state, expected):
    req = request("task.assign", None, kind="dev-assignment", assignee="senary")
    assert expected in outcome(route(req, "task.assign", [bead(**state)]))


@pytest.mark.parametrize(
    ("text", "expected", "reads"),
    [
        (f"I certify bead {TASK} is closed", "handled", 0),
        ("I certify bead hxd-phase-d.1 is closed", "REQUEST_INVALID", 0),
        ("", "BEAD_NOT_CLOSED", 1),
    ],
)
def test_self_certified_close_makes_no_bd_call(
    route, text, expected, reads, monkeypatch
):
    FakeBd.beads, FakeBd.calls = {TASK: bead("in_progress")}, []
    req = request("task.close", "close", "completed", values={"certify": text})
    assert expected in outcome(routes.route(req, "task.close", route.repo))
    assert len(FakeBd.calls) == reads


@pytest.mark.parametrize(
    "state,reported",
    [
        ({"status": "in_progress"}, "in_progress"),
        ({"status": "closed"}, "closed"),
        ({"blocker": "open"}, "blocked"),
    ],
)
def test_assign_not_ready_message_renders_status(route, state, reported):
    req = request("task.assign", None, kind="dev-assignment", assignee="senary")
    text = outcome(route(req, "task.assign", [bead(**state)]))
    assert "BEAD_NOT_READY" in text and reported in text
    assert "<" not in text


@pytest.mark.parametrize("result", ["refused", "cancelled"])
@pytest.mark.parametrize(
    "status,expected",
    [
        ("open", "handled"),
        ("in_progress", "BEAD_STILL_CLAIMED"),
        ("hooked", "BEAD_STILL_CLAIMED"),
        ("closed", "handled"),
    ],
)
def test_certify_does_not_bypass_refused_close_claim(route, result, status, expected):
    req = request(
        "task.close",
        "close",
        result,
        kind="task-refused",
        values={"certify": f"I certify bead {TASK} is closed"},
    )
    assert expected in outcome(route(req, "task.close", [bead(status)]))


@pytest.mark.parametrize(
    "hook,op,kind",
    [("task.start", "start", "task-start"), ("task.assign", None, "dev-assignment")],
)
def test_task_proceeds_when_bd_show_exceeds_hook_budget(
    route, monkeypatch, hook, op, kind
):
    io = load("hexide_hook_io")
    clock = [0.0]
    monkeypatch.setattr(io, "monotonic", lambda: clock[0])

    class SlowBd(FakeBd):
        def show(self, ids):
            clock[0] = checks.DEADLINE + 0.1
            raise subprocess.TimeoutExpired(["bd", "show", *ids], checks.DEADLINE)

    monkeypatch.setattr(checks, "Bd", SlowBd)
    req = request(hook, op, kind=kind, assignee="senary")
    assert "pass-through" in outcome(routes.route(req, hook, route.repo))
