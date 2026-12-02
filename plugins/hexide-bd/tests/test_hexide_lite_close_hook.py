"""Deterministic close-hook contract: design rows 1–8 and 13–17.

Dependency vocabulary validated against atm-bd develop 3620154. Auto-assignment
rows 9–12 are intentionally removed by hxd-oo6; successful close passes through.
"""

from __future__ import annotations

import ast
import importlib.util
import io
import json
from pathlib import Path
import sys
import tokenize

import pytest
from atm_bd_types import ErrorId, Hook, HookReply, HookRequest, Refusal

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills/hexide-lite/scripts"
    / "hexide-lite-task-close-hook.py"
)
spec = importlib.util.spec_from_file_location("hexide_lite_close_hook", SCRIPT)
assert spec is not None and spec.loader is not None
hook = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = hook
spec.loader.exec_module(hook)


def request_json(task_id="hxd-task"):
    return json.dumps(
        {
            "schema_version": "1.0.0",
            "hook": "task.close",
            "team": "hexide-bd",
            "phase": "m",
            "caller": {"identity": "senary", "team": "hexide-bd", "host": None},
            "custom": {},
            "request": {
                "home_dir": "/h",
                "current_dir": "/r",
                "caller_identity": "senary",
                "caller_team": "hexide-bd",
                "to": None,
                "message_source": {"Inline": "done"},
                "requires_ack": False,
                "task_id": task_id,
                "task_op": {"op": "close", "outcome": "completed"},
                "dry_run": False,
            },
        }
    )


class FakeReads:
    """Only the four read ports exist; unexpected access (including writes) fails."""

    def __init__(self, *, bead=None, phase=None, chain=None, inbox=None):
        self.values = {
            "bead": hook.Bead("hxd-task", "closed") if bead is None else bead,
            "phase_file": hook.PhaseFile("hxd-root", "hexide-lite")
            if phase is None
            else phase,
            "parent_chain": ["hxd-feature", "hxd-root"] if chain is None else chain,
            "inbox": hook.Inbox(0, 0) if inbox is None else inbox,
        }
        self.calls = []

    def bead(self, bead_id):
        self.calls.append(("bead", bead_id))
        return self.values["bead"]

    def phase_file(self, phase):
        self.calls.append(("phase_file", phase))
        return self.values["phase_file"]

    def parent_chain(self, bead_id):
        self.calls.append(("parent_chain", bead_id))
        return self.values["parent_chain"]

    def inbox(self, agent):
        self.calls.append(("inbox", agent))
        return self.values["inbox"]


def decide(reads):
    req = HookRequest.parse(request_json())
    assert isinstance(req, HookRequest), repr(req)
    reply = json.loads(hook.decide(req, reads).to_json(Hook.TASK_CLOSE))
    # Rows 14 and 16 apply to every core scenario, including all refusal paths.
    assert reply.get("atm-action", []) == []
    assert reply.get("actions", []) == []
    assert {name for name, _ in reads.calls} <= set(reads.values)
    return reply


def test_non_bead_is_not_applicable():
    reads = FakeReads(bead=hook.NotABead())
    assert decide(reads) == {"result": "not-applicable"}
    assert reads.calls == [("bead", "hxd-task")]


@pytest.mark.parametrize("port", ["bead", "phase_file", "parent_chain", "inbox"])
def test_failed_read_refuses_and_names_the_read(port):
    reads = FakeReads()
    reads.values[port] = hook.ReadFailure(port, "controlled read failure")
    reply = decide(reads)
    assert reply["result"] == "refused"
    assert port in reply["message"]


@pytest.mark.parametrize("chain", [[], ["hxd-feature", "hxd-unrelated-root"]])
def test_chain_that_does_not_reach_phase_root_is_not_applicable(chain):
    reads = FakeReads(chain=chain)
    assert decide(reads) == {"result": "not-applicable"}
    assert ("inbox", "senary") not in reads.calls


def test_other_profile_is_not_applicable():
    reads = FakeReads(phase=hook.PhaseFile("hxd-root", "hexide-swarm"))
    assert decide(reads) == {"result": "not-applicable"}
    assert ("inbox", "senary") not in reads.calls


@pytest.mark.parametrize("status", ["open", "in_progress", "blocked", "deferred"])
def test_each_non_closed_status_refuses_with_lookup_fix(status):
    reply = decide(FakeReads(bead=hook.Bead("hxd-task", status)))
    expected = json.loads(
        HookReply.refused(Refusal(ErrorId.BEAD_NOT_CLOSED, bead="hxd-task")).to_json(
            Hook.TASK_CLOSE
        )
    )
    assert reply == expected
    assert reply["result"] == "refused" and "BEAD_NOT_CLOSED" in reply["message"]


@pytest.mark.parametrize(("unread", "pending_ack"), [(1, 0), (0, 1), (1, 1)])
def test_unread_or_pending_ack_refuses(unread, pending_ack):
    reply = decide(FakeReads(inbox=hook.Inbox(unread, pending_ack)))
    assert reply["result"] == "refused"
    assert "INBOX_NOT_CLEAR" in reply["message"]


def test_closed_bead_with_clear_inbox_passes_through():
    reads = FakeReads()
    assert decide(reads) == {"result": "pass-through"}
    assert set(reads.calls) == {
        ("bead", "hxd-task"),
        ("phase_file", "m"),
        ("parent_chain", "hxd-task"),
        ("inbox", "senary"),
    }


@pytest.mark.parametrize("stdin", ["{", request_json()])
def test_edge_uses_fixed_stdin_and_injected_reads(monkeypatch, capsys, stdin):
    reads = FakeReads()
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
    hook.main(reads=reads)
    captured = capsys.readouterr()
    reply = json.loads(captured.out)
    assert captured.err == ""
    if stdin == "{":
        assert reply["result"] == "refused" and "REQUEST_INVALID" in reply["message"]
        assert reads.calls == []
    else:
        assert reply == {"result": "pass-through"}
    assert reply.get("atm-action", []) == []


def test_script_stays_within_one_hundred_production_lines():
    # Count the committed ruff@0.17.6-formatted source by the shared prodlines
    # rule: ignore blank lines, comments and module/class/function docstrings.
    source = SCRIPT.read_text()
    docstrings = set()
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(
                node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
            )
            and node.body
        ):
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                docstrings.update(range(first.lineno, first.end_lineno + 1))
    ignored = {
        tokenize.COMMENT,
        tokenize.NL,
        tokenize.NEWLINE,
        tokenize.INDENT,
        tokenize.DEDENT,
        tokenize.ENDMARKER,
    }
    code = set()
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type not in ignored:
            code.update(range(token.start[0], token.end[0] + 1))
    assert len(code - docstrings) <= 100


def test_cli_parent_chain_follows_parent_and_stops(monkeypatch):
    responses = {
        "child": [{"id": "child", "parent": "root"}],
        "root": [{"id": "root"}],
    }
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return type(
            "Result", (), {"returncode": 0, "stdout": json.dumps(responses[args[2]])}
        )()

    monkeypatch.setattr(hook.subprocess, "run", run)
    assert hook.CliReads().parent_chain("child") == ["child", "root"]
    assert calls == [
        ["bd", "show", "child", "--json"],
        ["bd", "show", "root", "--json"],
    ]


def test_cli_distinguishes_unknown_bead_from_read_failure(monkeypatch):
    def result(error):
        return type(
            "Result",
            (),
            {"returncode": 1, "stdout": json.dumps({"error": error}), "stderr": ""},
        )()

    monkeypatch.setattr(
        hook.subprocess,
        "run",
        lambda *args, **kwargs: result("no issues found matching IDs"),
    )
    assert isinstance(hook.CliReads().bead("missing"), hook.NotABead)
    monkeypatch.setattr(
        hook.subprocess, "run", lambda *args, **kwargs: result("database unavailable")
    )
    assert hook.CliReads().bead("missing") == hook.ReadFailure(
        "bead", "database unavailable"
    )


def test_foreign_repository_task_is_not_applicable(monkeypatch):
    calls = []

    def run(args, **kwargs):
        calls.append(args)
        return type(
            "Result",
            (),
            {
                "returncode": 1,
                "stdout": json.dumps(
                    {"error": "no issues found matching the provided IDs"}
                ),
                "stderr": "",
            },
        )()

    monkeypatch.setattr(hook.subprocess, "run", run)
    req = HookRequest.parse(request_json("foreign-123"))
    reply = hook.decide(req, hook.CliReads())
    assert json.loads(reply.to_json(Hook.TASK_CLOSE)) == {"result": "not-applicable"}
    assert calls == [["bd", "show", "foreign-123", "--json"]]
