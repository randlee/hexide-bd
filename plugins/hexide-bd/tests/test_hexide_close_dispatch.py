"""Every terminal close-diagram edge is exercised using controlled CLI responses."""

import ast
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

SCRIPT = Path(__file__).parents[1] / "task_close_hook_impl.py"
from hexide_test_support import load

close = load("task_close_hook_impl")
DIAGRAM = yaml.safe_load((SCRIPT.parent / "diagrams/dev-fix-close.yaml").read_text())
SHA = "0123456789abcdef0123456789abcdef01234567"
EDGE_BY_ID = {
    edge["id"]: edge for node in DIAGRAM["decisions"] for edge in node["edges"]
}
BASELINE = DIAGRAM["baseline"]
PHASE_TOML = (
    'root = "bo-root"\nexternal_repo = "."\n[plugin]\nprofile = "hexide-bd-lite"\n'
)
PROFILES = {
    "hexide": PHASE_TOML,
    "other-profile": '[plugin]\nprofile = "atm-bd-lite"\n',
}
CERTIFIED = "I certify bead bo-3 is closed"


def envelope(scenario):
    kind = scenario["request"]
    values = {"fixed": SHA}
    if kind == "completed-not-reproducible":
        values = {"not_reproducible": "controlled test"}
    if kind == "completed-declined":
        values = {"declined": "architect ruled not worth landing"}
    if kind == "completed-no-evidence":
        values = {}
    if kind == "completed-bad-evidence":
        values = {"fixed": 7}
    if scenario.get("route") == "qa":
        values = {"findings": []}
    certificates = {
        "valid": CERTIFIED,
        "missing-ack": "bead bo-3 is closed",
        "wrong-ack": "I certify bead bo-9 is closed",
        "malformed": {"claim": CERTIFIED},
    }
    if scenario.get("certify") in certificates:
        values["certify"] = certificates[scenario["certify"]]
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
            "message_source": {
                "Template": {
                    "canonical_template_path": "close.j2",
                    "canonical_template_root": ".",
                    "raw_file_bytes": [],
                    "var_file_values": {},
                    "explicit_values": values,
                    "environment_values": {},
                }
            },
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
    finding_records=None,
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
    if scenario["route"] in ("other-stage", "report"):
        bead["labels"] = ["stage:review"]
    if scenario["route"] == "other-phase":
        bead["metadata"]["phase"] = "other"
    if scenario["route"] == "no-stage":
        bead["labels"] = []
    if scenario["route"] == "no-phase-file":
        phase_exists = False
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir(exist_ok=True)
    if scenario.get("phase") == "missing":
        phase_exists = False
    if phase_exists:
        text = PROFILES[scenario.get("phase", "hexide")]
        phase.write_text("[" if scenario["route"] == "bad-config" else text)
    calls = []

    def runner(args, **kwargs):
        assert kwargs["env"]["ATM_IDENTITY"] == "dev"
        calls.append(tuple(args))
        code, stdout, stderr = 0, "", ""
        if args[0] == "bd":
            found = [r for r in finding_records or [] if r["id"] in args[3].split(",")]
            stdout = json.dumps([bead, *found])
            if scenario["bead"] == "not-a-bead":
                stdout = "[]"
            elif scenario["bead"] == "read-fails":
                code, stderr = 1, "database unavailable"
        elif args[0] == "git":
            code = {"refuses": 1, "git-fails": 128}.get(scenario["plugin"], git_exit)
        else:
            stdout = json.dumps(
                {
                    "bucket_counts": {
                        "unread": int(scenario["inbox"] == "unread"),
                        "pending_ack": int(scenario["inbox"] == "pending-ack"),
                    }
                }
            )
            if scenario["inbox"] == "read-fails":
                code, stderr = 1, "mailbox unavailable"
        return subprocess.CompletedProcess(args, code, stdout, stderr)

    payload = envelope(scenario)
    if scenario["request"] == "malformed":
        payload["request"]["dry_run"] = "invalid boolean"
    if scenario["request"] == "untyped":
        payload["request"].pop("task_op")
    stdin = json.dumps(payload)
    return json.loads(close.run(stdin, tmp_path, runner)), calls


@pytest.mark.parametrize("edge", list(EDGE_BY_ID.values()), ids=lambda edge: edge["id"])
def test_diagram_edges(tmp_path, edge):
    scenario = {**BASELINE, **edge.get("given", {})}
    if edge["id"] == "claim.no":
        scenario["request"] = "refused"
    target = edge["to"]
    nodes = {node["id"]: node for node in DIAGRAM["decisions"]}
    while target in nodes:
        next_edge = next(e for e in nodes[target]["edges"] if e.get("baseline"))
        target = next_edge["to"]
    outcome = DIAGRAM["outcomes"][target]
    reply, _ = execute(tmp_path, scenario)
    assert reply["result"] == outcome["result"]
    if outcome["result"] == "refused":
        assert reply["message"].startswith(outcome["error"] + ":")
    if outcome["result"] == "handled":
        assert [action["command"] for action in reply["atm-action"]] == outcome[
            "actions"
        ]


def test_profile_may_accept_without_decoding_evidence(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(
        close.dev,
        "verify_dev_evidence",
        lambda envelope, cwd, runner: calls.append(envelope["request"]["task_id"]),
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
    assert calls == [
        (
            "bd",
            "list",
            "--id",
            "bo-3",
            "--status",
            "open,in_progress,hooked,blocked,deferred,pinned,closed",
            "-n",
            "0",
            "--json",
        )
    ]


@pytest.mark.parametrize("stage", ["fix", "dev"])
def test_completed_close_has_no_owner_gate_and_uses_only_the_typed_sha(tmp_path, stage):
    reply, calls = execute(tmp_path, {"claim": "other"}, stage=stage)
    assert reply["result"] == "handled"
    assert ("git", "rev-parse", "--verify", "--quiet", f"{SHA}^{{commit}}") in calls
    assert ("atm", "list", "dev@t", "--json", "--limit", "1") in calls
    assert not any("ready" in call or "task.assign" in call for call in calls)


def test_not_reproducible_never_reads_git(tmp_path):
    reply, calls = execute(tmp_path, {"request": "completed-not-reproducible"})
    assert reply["result"] == "handled"
    assert all(call[0] != "git" for call in calls)


def test_declined_evidence_accepts_ruling_without_git(tmp_path):
    reply, calls = execute(tmp_path, {"request": "completed-declined"})
    assert reply["result"] == "handled"
    assert all(call[0] != "git" for call in calls)


@pytest.mark.parametrize("inbox", ["unread", "pending-ack"])
def test_dev_and_qa_refuse_the_same_controlled_inbox(tmp_path, inbox):
    replies = []
    for stage in ("dev", "qa"):
        reply, calls = execute(tmp_path, {"route": stage, "inbox": inbox}, stage=stage)
        assert ("atm", "list", "dev@t", "--json", "--limit", "1") in calls
        assert reply["result"] == "refused"
        assert reply["message"].startswith("INBOX_NOT_CLEAR:")
        replies.append(reply)
    assert replies[0] == replies[1]


@pytest.mark.parametrize(
    "values",
    [
        {"declined": ""},
        {"declined": 3},
        {"declined": "ruling", "fixed": SHA},
        {"declined": "ruling", "not_reproducible": "reason"},
    ],
)
def test_declined_evidence_must_be_nonempty_and_exclusive(tmp_path, values):
    envelope = {
        "request": {"message_source": {"Template": {"explicit_values": values}}}
    }
    assert close.dev.verify_dev_evidence(envelope, tmp_path) is not None


def test_git_read_error_refuses_as_unavailable_instead_of_missing_evidence(tmp_path):
    reply, calls = execute(tmp_path, git_exit=128)
    assert reply["result"] == "refused"
    assert reply["message"].startswith("CACHE_UNAVAILABLE:")


@pytest.mark.parametrize(
    "name",
    [SCRIPT.name, "dev_fix_task_close.py", "qa_task_close.py", "simple_cron.py"],
)
def test_hook_line_budget_and_import_surface(name):
    source = (SCRIPT.parent / name).read_text()
    assert len(source.splitlines()) <= 100
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names = [alias.name for alias in node.names]
            if name in (SCRIPT.name, "simple_cron.py") and (module, names) == (
                "atm_bd.hook_protocol",
                ["answer_doctor"],
            ):
                continue
            if name == "simple_cron.py" and (module, names) in (
                ("atm_bd", ["cron_collect"]),  # Rand 09:31/09:35
                ("atm_bd.bd", ["Bd"]),
            ):
                continue
            assert module != "atm_bd" and not module.startswith("atm_bd.")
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
    [(None, True), ("dev", False), ("review", False), ("subtask", True)],
)
def test_out_of_scope_is_not_applicable(tmp_path, stage, phase_exists):
    reply, calls = execute(tmp_path, stage=stage, phase_exists=phase_exists)
    assert reply["result"] == "not-applicable"
    # Without a phase file the hexide gate answers before any bd call.
    assert calls == (
        [
            (
                "bd",
                "list",
                "--id",
                "bo-3",
                "--status",
                "open,in_progress,hooked,blocked,deferred,pinned,closed",
                "-n",
                "0",
                "--json",
            )
        ]
        if phase_exists
        else []
    )


@pytest.mark.parametrize("stage", ["plan", "review", "triage", "land"])
def test_report_stages_are_not_applicable(tmp_path, stage):
    """Rand 16 Dec: stages in no close diagram are not-applicable."""
    reply, calls = execute(tmp_path, stage=stage, phase_exists=True)
    assert reply == {"result": "not-applicable"}
    assert calls == [
        (
            "bd",
            "list",
            "--id",
            "bo-3",
            "--status",
            "open,in_progress,hooked,blocked,deferred,pinned,closed",
            "-n",
            "0",
            "--json",
        )
    ]


def test_missing_bd_executable_is_cache_unavailable(tmp_path):
    def runner(*args, **kwargs):
        raise FileNotFoundError("bd executable missing")

    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)
    reply = json.loads(close.run(json.dumps(envelope(BASELINE)), tmp_path, runner))
    assert reply["result"] == "refused"


def test_phase_read_failure_is_not_applicable(tmp_path, monkeypatch):
    """The hexide gate cannot read the phase file: not a running hexide phase."""
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    phase.write_text(PHASE_TOML)
    bead = {"metadata": {"phase": "bo"}, "labels": ["stage:dev"]}

    def runner(args, **kwargs):
        return subprocess.CompletedProcess(args, 0, json.dumps([bead]), "")

    def missing_phase(_path, *args, **kwargs):
        raise FileNotFoundError("phase read failed")

    monkeypatch.setattr(Path, "read_text", missing_phase)
    reply = json.loads(close.run(json.dumps(envelope(BASELINE)), tmp_path, runner))
    assert reply["result"] == "not-applicable"


@pytest.mark.parametrize(
    "stdin",
    [json.dumps({"caller": {"identity": "dev"}, "team": "t", "phase": "bo"}), "{"],
)
def test_untyped_close_is_not_applicable(tmp_path, stdin):
    """Rand 16 Dec: untyped is not-applicable, also inside a hexide phase."""
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)
    result = json.loads(close.run(stdin, tmp_path))
    assert result == {"result": "not-applicable"}
    assert EDGE_BY_ID["request.untyped"]["to"] == "not-applicable"


@pytest.mark.parametrize(
    ("overrides", "warning"),
    [
        ({"request": "completed-no-evidence"}, "FIX_EVIDENCE"),
        ({"request": "completed-bad-evidence"}, "FIX_EVIDENCE"),
        ({"plugin": "refuses"}, "FIX_EVIDENCE"),
        ({"bead": "open", "claim": "caller"}, "BEAD_NOT_CLOSED"),
        ({"inbox": "unread"}, "INBOX_NOT_CLEAR"),
        ({"inbox": "pending-ack"}, "INBOX_NOT_CLEAR"),
        (
            {"request": "refused", "bead": "in_progress", "claim": "caller"},
            "BEAD_STILL_CLAIMED",
        ),
    ],
)
def test_rejection_conditions_refuse_with_remedy(tmp_path, overrides, warning):
    reply, _ = execute(tmp_path, overrides)
    assert reply["result"] == "refused"
    assert reply["message"].startswith(warning + ":")


@pytest.mark.parametrize("poured", [False, True])
def test_installed_close_routes_qa_and_reuses_bead_read(tmp_path, poured):
    phase = tmp_path / ".atm-bd/phase-bo.toml"
    phase.parent.mkdir()
    phase.write_text(PHASE_TOML)
    payload = envelope(BASELINE)
    payload["request"]["message_source"] = {
        "Template": {
            "canonical_template_path": "qa-close.j2",
            "canonical_template_root": ".",
            "raw_file_bytes": [],
            "var_file_values": {},
            "explicit_values": {"findings": [{"id": "finding-1"}]},
            "environment_values": {},
        }
    }
    qa_bead = {
        "id": "bo-3",
        "status": "closed",
        "assignee": "dev",
        "labels": ["stage:qa"],
        "metadata": {"phase": "bo"},
    }
    finding = {
        "id": "finding-1",
        "labels": ["stage:finding"],
        "parent": "bo-root",
    }
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        if args[:2] == ("bd", "list"):  # bd omits an id it cannot find
            found = [qa_bead, finding] if poured else [qa_bead]
            return subprocess.CompletedProcess(args, 0, json.dumps(found), "")
        return subprocess.CompletedProcess(
            args, 0, json.dumps({"bucket_counts": {"unread": 0, "pending_ack": 0}}), ""
        )

    reply = json.loads(close.run(json.dumps(payload), tmp_path, runner))
    # Rand 16 Dec: one bd call, `Bd.ids([task, f1, ...])` (hook-strategy rule 4).
    assert [a for a in calls if a[0] == "bd"] == [
        (
            "bd",
            "list",
            "--id",
            "bo-3,finding-1",
            "--status",
            "open,in_progress,hooked,blocked,deferred,pinned,closed",
            "-n",
            "0",
            "--json",
        )
    ]
    if poured:
        assert reply["result"] == "handled"
        assert [a["command"] for a in reply["atm-action"]] == [
            "task.close",
            "cron.trigger",
        ]
    else:
        assert reply["result"] == "refused"
        assert reply["message"].startswith("FINDINGS_NOT_POURED:")


@pytest.mark.parametrize("certify", [None, "valid"])
def test_close_without_outcome_is_not_applicable(tmp_path, monkeypatch, certify):
    """Rand 16 Dec: no typed outcome is untyped, so not-applicable (atm-bd#454)."""
    original = envelope

    def no_outcome(scenario):
        payload = original(scenario)
        payload["request"]["task_op"] = {"op": "start"}
        return payload

    monkeypatch.setattr(sys.modules[__name__], "envelope", no_outcome)
    reply, _ = execute(tmp_path, {"certify": certify} if certify else {})
    assert reply == {"result": "not-applicable"}


@pytest.mark.parametrize("route", ["dev-fix", "qa"])
@pytest.mark.parametrize("certify", ["missing-ack", "wrong-ack"])
def test_self_certify_requires_completion_acknowledgement(tmp_path, route, certify):
    reply, calls = execute(tmp_path, {"route": route, "certify": certify})
    assert reply["result"] == "refused"
    assert reply["message"].startswith("REQUEST_INVALID:")
    assert "certify" in reply["message"]
    assert "cause=I certify bead bo-3 is closed." in reply["message"]
    assert calls == []


@pytest.mark.parametrize("field", ["message_source", "request"])
def test_invalid_close_model_in_hexide_phase_is_refused(tmp_path, monkeypatch, field):
    original = envelope

    def invalid_model(values):
        payload = original(values)
        if field == "message_source":
            payload["request"]["message_source"] = {"Unexpected": {}}
        else:
            payload["request"]["dry_run"] = "invalid boolean"
        return payload

    monkeypatch.setattr(sys.modules[__name__], "envelope", invalid_model)
    reply, calls = execute(tmp_path)
    assert reply["result"] == "refused"
    assert reply["message"].startswith("REQUEST_INVALID:")
    assert "request" in reply["message"]
    assert calls == []


@pytest.mark.parametrize("hook_name", ["TASK_CLOSE", "TASK_START", "TASK_ASSIGN"])
def test_model_parse_exception_is_strict_only_for_close(
    tmp_path, monkeypatch, hook_name
):
    from types import SimpleNamespace

    protocol = load("hexide_hook_io")
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)

    def invalid_model(raw):
        raise ValueError("controlled model validation failure")

    def forbidden(*args, **kwargs):
        pytest.fail("invalid input invoked a handler or external command")

    monkeypatch.setattr(
        protocol.types, "HookRequest", SimpleNamespace(parse=invalid_model)
    )
    result = json.loads(
        protocol.run_hook(
            forbidden,
            json.dumps(envelope(BASELINE)),
            tmp_path,
            forbidden,
            hook=getattr(protocol.types.Hook, hook_name),
        )
    )
    assert result["result"] == (
        "refused" if hook_name == "TASK_CLOSE" else "not-applicable"
    )
    if hook_name == "TASK_CLOSE":
        assert result["message"].startswith("REQUEST_INVALID:")
