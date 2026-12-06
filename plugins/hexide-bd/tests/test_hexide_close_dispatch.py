"""Every terminal close-diagram edge is exercised using controlled CLI responses."""

import ast
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SCRIPT = Path(__file__).parents[1] / "task_close_hook_impl.py"
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location("hexide_owned_close", SCRIPT)
close = importlib.util.module_from_spec(spec)
spec.loader.exec_module(close)
DIAGRAM = yaml.safe_load((SCRIPT.parent / "diagrams/dev-fix-close.yaml").read_text())
SHA = "0123456789abcdef0123456789abcdef01234567"
EDGE_BY_ID = {
    edge["id"]: edge for node in DIAGRAM["decisions"] for edge in node["edges"]
}
BASELINE = {
    "request": "completed",
    "bead": "closed",
    "claim": "caller",
    "route": "dev",
    "plugin": "ok",
    "inbox": "clear",
}


def envelope(scenario):
    kind = scenario["request"]
    report = f'```json\n{{"fixed":"{SHA}"}}\n```'
    if kind == "completed-not-reproducible":
        report = '```json\n{"not_reproducible":"controlled test"}\n```'
    if kind == "completed-no-evidence":
        report = "no evidence"
    if kind == "completed-bad-evidence":
        report = '```json\n{"fixed": 7}\n```'
    return {
        "schema_version": "1.0.0",
        "hook": "task.close",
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
            "message_source": {"Inline": report},
            "requires_ack": False,
            "task_id": "bo-3",
            "task_op": {
                "op": "close",
                "outcome": kind if kind in ("refused", "cancelled") else "completed",
            },
            "dry_run": False,
        },
    }


def execute(
    tmp_path,
    overrides=None,
    metadata_phase="bo",
    stage="dev",
    git_exit=0,
    phase_exists=True,
):
    scenario = {**BASELINE, **(overrides or {})}
    bead = {
        "id": "bo-3",
        "status": scenario["bead"],
        "labels": [f"stage:{stage}"] if stage is not None else [],
        "assignee": {"caller": "dev", "other": "other", "none": None}[
            scenario["claim"]
        ],
        "metadata": {} if metadata_phase is None else {"phase": metadata_phase},
    }
    if scenario["route"] == "qa":
        bead["labels"] = ["stage:qa"]
    if scenario["route"] == "other-stage":
        bead["labels"] = ["stage:review"]
    if scenario["route"] == "other-phase":
        bead["metadata"]["phase"] = "other"
    if scenario["route"] == "no-stage":
        bead["labels"] = []
    if scenario["route"] == "no-phase-file":
        phase_exists = False
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir(exist_ok=True)
    if phase_exists:
        phase.write_text(
            "[" if scenario["route"] == "bad-config" else 'external_repo = "."\n'
        )
    calls = []

    def runner(args, **kwargs):
        assert os.environ.get("ATM_IDENTITY") == "dev"
        calls.append(tuple(args))
        code, stdout, stderr = 0, "", ""
        if args[0] == "bd":
            stdout = json.dumps([bead])
            if scenario["bead"] in ("not-a-bead", "read-fails"):
                code, stderr = (
                    1,
                    "no issue found matching"
                    if scenario["bead"] == "not-a-bead"
                    else "database unavailable",
                )
        elif args[0] == "git":
            code = {"refuses": 1, "git-fails": 128}.get(scenario["plugin"], git_exit)
        else:
            count = int(
                ("--unread" in args and scenario["inbox"] == "unread")
                or ("--pending-ack" in args and scenario["inbox"] == "pending-ack")
            )
            stdout = json.dumps({"count": count})
            if scenario["inbox"] == "read-fails":
                code, stderr = 1, "mailbox unavailable"
        return subprocess.CompletedProcess(args, code, stdout, stderr)

    stdin = (
        "{}" if scenario["request"] == "malformed" else json.dumps(envelope(scenario))
    )
    return json.loads(close.run(stdin, tmp_path, runner)), calls


@pytest.mark.parametrize(
    ("edge_id", "overrides", "expected"),
    [
        ("outcome.completed", {}, "handled"),
        (
            "outcome.refused-cancelled",
            {"request": "refused", "bead": "open"},
            "handled",
        ),
        ("verify.next", {}, "handled"),
        ("closed.next", {}, "handled"),
        ("inbox.next", {}, "handled"),
        ("claim.next", {"request": "cancelled", "bead": "open"}, "handled"),
    ],
)
def test_diagram_edges(tmp_path, edge_id, overrides, expected):
    assert edge_id in EDGE_BY_ID
    reply, calls = execute(tmp_path, overrides)
    assert reply["result"] == expected
    if expected == "handled":
        assert [action["command"] for action in reply["atm-action"]] == [
            "task.close",
            "cron.trigger",
        ]
        if overrides.get("request", "completed") == "completed":
            assert any(call[0] == "git" for call in calls)
            assert sum(call[:2] == ("atm", "list") for call in calls) == 2
        else:
            assert not any(call[0] == "git" for call in calls)
    else:
        assert "atm-action" not in reply
        assert not any(call[0] == "git" for call in calls)


def test_profile_may_accept_without_decoding_evidence(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(
        close,
        "verify_dev_evidence",
        lambda req, bead, cwd, runner: calls.append(bead["id"]),
    )
    reply, _ = execute(tmp_path, {"request": "completed-no-evidence"})
    assert reply["result"] == "handled"
    assert calls == ["bo-3"]


@pytest.mark.parametrize("metadata_phase", [None, "other", "../bo", "/bo"])
def test_missing_or_other_metadata_phase_never_falls_back_to_request_phase(
    tmp_path, metadata_phase
):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-other.toml").write_text('root = "other"')
    reply, calls = execute(tmp_path, metadata_phase=metadata_phase)
    assert reply["result"] == "not-applicable"
    assert calls == [("bd", "show", "bo-3", "--json")]


@pytest.mark.parametrize("stage", ["fix", "dev"])
def test_completed_close_has_no_owner_gate_and_uses_only_the_typed_sha(tmp_path, stage):
    reply, calls = execute(tmp_path, {"claim": "other"}, stage=stage)
    assert reply["result"] == "handled"
    assert ("git", "rev-parse", "--verify", "--quiet", f"{SHA}^{{commit}}") in calls
    assert ("atm", "list", "dev@t", "--unread", "--json") in calls
    assert ("atm", "list", "dev@t", "--pending-ack", "--json") in calls
    assert not any("ready" in call or "task.assign" in call for call in calls)


def test_not_reproducible_never_reads_git(tmp_path):
    reply, calls = execute(tmp_path, {"request": "completed-not-reproducible"})
    assert reply["result"] == "handled"
    assert all(call[0] != "git" for call in calls)


def test_git_read_error_refuses_as_unavailable_instead_of_missing_evidence(tmp_path):
    reply, calls = execute(tmp_path, git_exit=128)
    assert reply["result"] == "pass-through"
    assert next(c for c in calls if c[:2] == ("atm", "send"))[3].startswith(
        "CACHE_UNAVAILABLE:"
    )


def test_hook_line_budget_and_import_surface():
    source = SCRIPT.read_text()
    assert len(source.splitlines()) <= 100
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            assert node.module != "atm_bd" and not node.module.startswith("atm_bd.")
        if isinstance(node, ast.Import):
            assert all(
                alias.name != "atm_bd" and not alias.name.startswith("atm_bd.")
                for alias in node.names
            )


@pytest.mark.parametrize("status", ["open", "in_progress", "hooked", "closed"])
@pytest.mark.parametrize("assignee", ["caller", "other", "none"])
def test_cancelled_claim_warning(tmp_path, status, assignee):
    reply, calls = execute(
        tmp_path, {"request": "cancelled", "bead": status, "claim": assignee}
    )
    claimed = status in ("in_progress", "hooked") and assignee == "caller"
    assert reply["result"] == ("refused" if claimed else "handled")
    if not claimed:
        assert [action["command"] for action in reply["atm-action"]] == [
            "task.close",
            "cron.trigger",
        ]
    if claimed:
        assert reply["message"].startswith("BEAD_STILL_CLAIMED:")


@pytest.mark.parametrize(
    "stage,phase_exists",
    [(None, True), ("dev", False), ("review", True), ("land", True), ("subtask", True)],
)
def test_out_of_scope_is_not_applicable(tmp_path, stage, phase_exists):
    reply, calls = execute(tmp_path, stage=stage, phase_exists=phase_exists)
    assert reply["result"] == "not-applicable"
    assert calls == [("bd", "show", "bo-3", "--json")]


def test_missing_bd_executable_is_cache_unavailable(tmp_path):
    def runner(*args, **kwargs):
        raise FileNotFoundError("bd executable missing")

    reply = json.loads(close.run(json.dumps(envelope(BASELINE)), tmp_path, runner))
    assert reply["result"] == "pass-through"


def test_phase_read_failure_is_cache_unavailable(tmp_path, monkeypatch):
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    phase.write_text('external_repo = "."\n')
    bead = {"metadata": {"phase": "bo"}, "labels": ["stage:dev"]}

    def runner(args, **kwargs):
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    def missing_phase(_path, *args, **kwargs):
        raise FileNotFoundError("phase read failed")

    monkeypatch.setattr(Path, "read_text", missing_phase)
    reply = json.loads(close.run(json.dumps(envelope(BASELINE)), tmp_path, runner))
    assert reply["result"] == "pass-through"


def test_malformed_close_warns_caller_when_extractable(tmp_path):
    sent = []

    def runner(args, **kwargs):
        sent.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")

    payload = {"caller": {"identity": "dev"}, "team": "t"}
    result = json.loads(close.run(json.dumps(payload), tmp_path, runner))
    assert result["result"] == "pass-through"
    assert len(sent) == 1 and sent[0][:3] == ("atm", "send", "dev@t")
    assert sent[0][3].startswith("REQUEST_INVALID:")


def test_malformed_close_without_caller_warns_stderr(tmp_path, capsys):
    result = json.loads(close.run("{", tmp_path))
    assert result["result"] == "pass-through"
    assert "REQUEST_INVALID:" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("overrides", "warning"),
    [
        ({"request": "completed-no-evidence"}, "FIX_EVIDENCE"),
        ({"request": "completed-bad-evidence"}, "FIX_EVIDENCE"),
        ({"plugin": "refuses"}, "FIX_EVIDENCE"),
        ({"bead": "open"}, "BEAD_NOT_CLOSED"),
        ({"inbox": "unread"}, "INBOX_NOT_CLEAR"),
        ({"inbox": "pending-ack"}, "INBOX_NOT_CLEAR"),
        ({"request": "refused", "bead": "in_progress"}, "BEAD_STILL_CLAIMED"),
    ],
)
def test_rejection_conditions_refuse_with_remedy(tmp_path, overrides, warning):
    reply, _ = execute(tmp_path, overrides)
    assert reply["result"] == "refused"
    assert reply["message"].startswith(warning + ":")
