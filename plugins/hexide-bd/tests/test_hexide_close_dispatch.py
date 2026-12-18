"""Profile close decisions through the released router, with controlled commands."""

import ast
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import yaml
from atm_bd.bd import Bd
from atm_bd.route_hook import worker
from atm_bd_types import HookReply, HookRequest, Refusal
from pydantic import ValidationError
from hexide_test_support import ROOT, load

MODELS = load("hexide_models")
SCRIPT = ROOT / "dev_fix_task_close.py"
DIAGRAM = yaml.safe_load((ROOT / "diagrams/dev-fix-close.yaml").read_text())
EDGE_BY_ID = {
    edge["id"]: edge for node in DIAGRAM["decisions"] for edge in node["edges"]
}
BASELINE = {
    "phase": "hexide",
    "request": "completed",
    "route": "dev-fix",
    **DIAGRAM["baseline"],
}
SHA = "0123456789abcdef0123456789abcdef01234567"
PHASE_TOML = (
    'root = "bo-root"\nexternal_repo = "."\n[plugin]\nprofile = "hexide-bd-lite"\n'
)
PROFILES = {"hexide": PHASE_TOML, "other-profile": '[plugin]\nprofile="atm-bd-lite"\n'}
CERTIFIED = "I certify bead bo-root.task is closed"


def template(kind, values):
    return {
        "Template": {
            "canonical_template_path": kind + ".j2",
            "canonical_template_root": ".",
            "raw_file_bytes": list(f"---\nmetadata:\n  type: {kind}\n---\n".encode()),
            "var_file_values": {},
            "explicit_values": values,
            "environment_values": {},
        }
    }


def routed(raw, cwd, runner):
    """Invoke native routing, not a second implementation of its gates."""
    with (
        patch.dict(
            sys.modules,
            {
                "hexide_bd": sys.modules["hexide_bd_tests"],
                **{
                    f"hexide_bd.{name}": load(name)
                    for name in (
                        "hexide_models",
                        "dev_fix_task_close",
                        "qa_task_close",
                        "task_start_hook_impl",
                        "task_assign_hook_impl",
                        "hexide_close_common",
                    )
                },
            },
        ),
        patch(
            "atm_bd.routes.plugins.profile_root",
            side_effect=lambda name: ROOT.parent / name / "assets",
        ),
        patch.object(Path, "cwd", return_value=cwd),
        patch("subprocess.run", runner),
        patch.object(load("hexide_hook_io"), "monotonic", return_value=100.0),
        patch("atm_bd.routes.Bd", return_value=Bd(cwd, runner=runner)),
    ):
        return worker(raw)


close = SimpleNamespace(
    dev=load("dev_fix_task_close"), qa=load("qa_task_close"), run=routed
)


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
        "missing-ack": "bead bo-root.task is closed",
        "wrong-ack": "I certify bead bo-9 is closed",
        "malformed": {"claim": CERTIFIED},
    }
    if scenario.get("certify") in certificates:
        values["certify"] = certificates[scenario["certify"]]
    values["phase"] = "bo"
    source = template(
        "task-refused"
        if kind in ("refused", "cancelled")
        else "qa-close"
        if scenario.get("route") == "qa"
        else "dev-close",
        values,
    )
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
            "message_source": source,
            "requires_ack": False,
            "task_id": "bo-root.task",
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
        "id": "bo-root.task",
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
        if args[0] != "bd":
            assert kwargs["env"]["ATM_IDENTITY"] == "dev"
        calls.append(tuple(args))
        code, stdout, stderr = 0, "", ""
        if args[0] == "bd":
            found = [r for r in finding_records or [] if r["id"] in args[2:-1]]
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
    source = payload["request"]["message_source"].get("Template")
    if source:
        source["explicit_values"].setdefault("phase", "bo")
        if not source.get("raw_file_bytes"):
            kind = (
                "findings-audit-close"
                if stage == "findings-audit"
                else "qa-close"
                if stage == "qa"
                else "dev-close"
            )
            source["raw_file_bytes"] = template(kind, {})["Template"]["raw_file_bytes"]
    stdin = json.dumps(payload)
    return json.loads(close.run(stdin, tmp_path, runner)), calls


@pytest.mark.parametrize("edge", list(EDGE_BY_ID.values()), ids=lambda edge: edge["id"])
def test_diagram_edges(tmp_path, edge):
    scenario = {**BASELINE, **edge.get("given", {})}
    if edge["id"] == "claim.no":
        scenario["request"] = "refused"
    reply, _ = execute(tmp_path, scenario)
    target = edge["to"]
    nodes = {node["id"]: node for node in DIAGRAM["decisions"]}
    while target in nodes:
        target = next(e for e in nodes[target]["edges"] if e.get("baseline"))["to"]
    outcome = DIAGRAM["outcomes"][target]
    assert reply["result"] == outcome["result"]
    if outcome["result"] == "refused":
        assert reply["message"].startswith(outcome["error"] + ":")
    if outcome["result"] == "handled":
        assert [a["command"] for a in reply["atm-action"]] == outcome["actions"]


@pytest.mark.parametrize(
    "values",
    [
        {},
        {"phase": "bo"},
        {"phase": "bo", "fixed": 7},
        {"phase": "bo", "fixed": ""},
        {"phase": "bo", "fixed": SHA, "declined": "reason"},
    ],
)
def test_dev_model_rejects_invalid_evidence(values):
    with pytest.raises(ValidationError):
        MODELS.DevClose.model_validate(values)


@pytest.mark.parametrize("key", ["fixed", "declined", "not_reproducible"])
def test_dev_model_accepts_each_evidence(key):
    variables = MODELS.DevClose.model_validate({"phase": "bo", key: SHA})
    assert getattr(variables, key) == SHA


@pytest.mark.parametrize("stage", ["dev", "fix"])
def test_completed_close_has_no_owner_gate_and_uses_only_typed_sha(tmp_path, stage):
    reply, calls = execute(tmp_path, {"claim": "other"}, stage=stage)
    assert reply["result"] == "handled"
    assert ("git", "rev-parse", "--verify", "--quiet", f"{SHA}^{{commit}}") in calls
    assert ("atm", "list", "dev@t", "--json", "--limit", "1") in calls
    assert not any("ready" in c or "task.assign" in c for c in calls)


@pytest.mark.parametrize(
    "evidence_request", ["completed-not-reproducible", "completed-declined"]
)
def test_nonfixed_evidence_never_reads_git(tmp_path, evidence_request):
    reply, calls = execute(tmp_path, {"request": evidence_request})
    assert reply["result"] == "handled"
    assert all(c[0] != "git" for c in calls)


@pytest.mark.parametrize("inbox", ["unread", "pending-ack", "read-fails"])
@pytest.mark.parametrize("stage", ["dev", "qa"])
def test_inbox_refusals(tmp_path, inbox, stage):
    reply, _ = execute(tmp_path, {"route": stage, "inbox": inbox}, stage=stage)
    assert reply["result"] == "refused"
    assert reply["message"].startswith(
        ("CACHE_UNAVAILABLE" if inbox == "read-fails" else "INBOX_NOT_CLEAR") + ":"
    )


@pytest.mark.parametrize("status", ["open", "in_progress", "hooked", "closed"])
@pytest.mark.parametrize("assignee", ["caller", "other", "none"])
@pytest.mark.parametrize("outcome", ["refused", "cancelled"])
def test_claim_warning(tmp_path, status, assignee, outcome):
    reply, calls = execute(
        tmp_path, {"request": outcome, "bead": status, "claim": assignee}
    )
    expected = assignee == "caller" and status in ("in_progress", "hooked")
    assert reply["result"] == ("refused" if expected else "handled")
    if expected:
        assert reply["message"].startswith("BEAD_STILL_CLAIMED:")
    assert [c[0] for c in calls] == ["bd"]


@pytest.mark.parametrize(
    "invalid",
    [
        None,
        False,
        0,
        True,
        12,
        "bead bo-root.task is closed",
        "I certify bead bo-9 is closed",
        CERTIFIED + " ",
        {"claim": CERTIFIED},
        [CERTIFIED],
    ],
)
def test_invalid_certify_refused_before_commands(tmp_path, monkeypatch, invalid):
    original = envelope

    def altered(scenario):
        payload = original(scenario)
        payload["request"]["message_source"]["Template"]["explicit_values"][
            "certify"
        ] = invalid
        return payload

    monkeypatch.setattr(sys.modules[__name__], "envelope", altered)
    reply, calls = execute(tmp_path)
    assert reply["result"] == "refused"
    assert reply["message"].startswith("REQUEST_INVALID:")
    assert "certify" in reply["message"]
    assert calls == []


@pytest.mark.parametrize("stage", ["dev", "qa"])
@pytest.mark.parametrize("bead", ["read-fails", "open"])
def test_certify_skips_bd_but_checks_evidence_and_inbox(tmp_path, stage, bead):
    reply, calls = execute(
        tmp_path, {"certify": "valid", "route": stage, "bead": bead}, stage=stage
    )
    assert reply["result"] == "handled"
    assert not any(c[0] == "bd" for c in calls)
    assert any(c[0] == "atm" for c in calls)
    assert any(c[0] == "git" for c in calls) == (stage == "dev")


@pytest.mark.parametrize("stage", ["dev", "qa"])
def test_certify_keeps_inbox_refusal(tmp_path, stage):
    reply, calls = execute(
        tmp_path, {"certify": "valid", "route": stage, "inbox": "unread"}, stage=stage
    )
    assert reply["message"].startswith("INBOX_NOT_CLEAR:")
    assert not any(c[0] == "bd" for c in calls)


def test_git_read_error_is_cache_unavailable(tmp_path):
    reply, _ = execute(tmp_path, git_exit=128)
    assert reply["message"].startswith("CACHE_UNAVAILABLE:")


def test_self_certified_report_has_no_evidence_check(tmp_path):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)
    payload = envelope(BASELINE)
    payload["request"]["message_source"] = template(
        "report-close",
        {"phase": "bo", "report": "reports/review.json", "certify": CERTIFIED},
    )

    def forbidden(*args, **kwargs):
        pytest.fail("report close invoked evidence, bd or inbox checks")

    assert json.loads(routed(json.dumps(payload), tmp_path, forbidden)) == {
        "result": "not-applicable"
    }


@pytest.mark.parametrize(
    "name",
    [
        "dev_fix_task_close.py",
        "qa_task_close.py",
        "hexide_close_common.py",
        "simple_cron.py",
    ],
)
def test_profile_close_scripts_stay_within_line_limit(name):
    assert len((ROOT / name).read_text().splitlines()) <= 100
    for node in ast.walk(ast.parse((ROOT / name).read_text())):
        if isinstance(node, ast.ImportFrom):
            module, names = node.module or "", [alias.name for alias in node.names]
            if name == "simple_cron.py" and (module, names) in (
                ("atm_bd.hook_protocol", ["answer_doctor"]),
                ("atm_bd", ["cron_collect"]),
                ("atm_bd.bd", ["Bd"]),
            ):
                continue
            assert module != "atm_bd" and not module.startswith("atm_bd.")
        if isinstance(node, ast.Import):
            assert all(
                alias.name != "atm_bd" and not alias.name.startswith("atm_bd.")
                for alias in node.names
            )


@pytest.mark.parametrize("kind", ["dev-close", "qa-close", "findings-audit-close"])
@pytest.mark.parametrize("stage", ["plan", "review", "triage", "land"])
def test_close_routes_ignore_unlisted_stages(tmp_path, kind, stage):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)
    payload = envelope(BASELINE)
    values = {
        "phase": "bo",
        **({"fixed": SHA} if kind == "dev-close" else {"findings": []}),
    }
    payload["request"]["message_source"] = template(kind, values)
    calls = []

    def runner(args, **kwargs):
        calls.append(tuple(args))
        assert args[0] == "bd", "out-of-stage close performed profile commands"
        return subprocess.CompletedProcess(
            args,
            0,
            json.dumps(
                [
                    {
                        "id": "bo-root.task",
                        "status": "closed",
                        "labels": [f"stage:{stage}"],
                        "metadata": {"phase": "bo"},
                    }
                ]
            ),
            "",
        )

    assert json.loads(routed(json.dumps(payload), tmp_path, runner)) == {
        "result": "not-applicable"
    }
    assert calls == [("bd", "show", "bo-root.task", "--json")]


def test_certify_retains_fixed_commit_refusal(tmp_path):
    reply, calls = execute(tmp_path, {"certify": "valid", "plugin": "refuses"})
    assert reply["message"].startswith("FIX_EVIDENCE:")
    assert [call[0] for call in calls] == ["git"]


@pytest.mark.parametrize(
    "kind,stage,error",
    [
        ("dev-close", "dev", None),
        ("qa-close", "qa", None),
        ("qa-close", "dev", "FIX_EVIDENCE"),
        ("dev-close", "qa", "REQUEST_INVALID"),
    ],
)
def test_close_dispatch_uses_bead_stage(tmp_path, kind, stage, error):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)
    payload = envelope(BASELINE)
    payload["request"]["message_source"] = template(
        kind,
        {
            "phase": "bo",
            **({"fixed": SHA} if kind == "dev-close" else {"findings": []}),
        },
    )
    calls = []

    def runner(args, **kwargs):
        calls.append(tuple(args))
        data = (
            [
                {
                    "id": "bo-root.task",
                    "status": "closed",
                    "assignee": "dev",
                    "labels": [f"stage:{stage}"],
                    "metadata": {"phase": "bo"},
                }
            ]
            if args[0] == "bd"
            else {"bucket_counts": {"unread": 0, "pending_ack": 0}}
        )
        return subprocess.CompletedProcess(args, 0, json.dumps(data), "")

    reply = json.loads(routed(json.dumps(payload), tmp_path, runner))
    assert [call for call in calls if call[0] == "bd"] == [
        ("bd", "show", "bo-root.task", "--json")
    ]
    assert reply["result"] == ("refused" if error else "handled")
    if error:
        assert reply["message"].startswith(error + ":")
        assert [call[0] for call in calls] == ["bd"]


@pytest.mark.parametrize("qa", [False, True])
def test_certified_close_chooses_verifier_from_vars(tmp_path, qa):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)
    payload = envelope(BASELINE)
    values = {
        "phase": "bo",
        "certify": CERTIFIED,
        **({"findings": []} if qa else {"fixed": SHA}),
    }
    payload["request"]["message_source"] = template(
        "dev-close" if qa else "qa-close", values
    )
    calls = []

    def runner(args, **kwargs):
        calls.append(tuple(args))
        assert args[0] != "bd", "certified close read bd"
        return subprocess.CompletedProcess(
            args, 0, json.dumps({"bucket_counts": {"unread": 0, "pending_ack": 0}}), ""
        )

    reply = json.loads(routed(json.dumps(payload), tmp_path, runner))
    assert reply["result"] == "handled"
    assert [call[0] for call in calls] == (["atm"] if qa else ["git", "atm"])


@pytest.mark.parametrize("source", ["untyped", "empty", "phase-only"])
def test_loose_close_model_preserves_empty_call_refusals(tmp_path, source):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-bo.toml").write_text(PHASE_TOML)
    payload = envelope(BASELINE)
    payload["request"]["message_source"] = (
        {"Inline": ""}
        if source == "untyped"
        else template("dev-close", {"phase": "bo"} if source == "phase-only" else {})
    )
    calls = []

    def runner(args, **kwargs):
        calls.append(tuple(args))
        assert args[0] == "bd"
        return subprocess.CompletedProcess(
            args,
            0,
            json.dumps(
                [
                    {
                        "id": "bo-root.task",
                        "status": "closed",
                        "labels": ["stage:dev"],
                        "metadata": {"phase": "bo"},
                    }
                ]
            ),
            "",
        )

    reply = json.loads(routed(json.dumps(payload), tmp_path, runner))
    assert reply["result"] == "refused"
    assert reply["message"].startswith(
        ("FIX_EVIDENCE" if source == "phase-only" else "REQUEST_INVALID") + ":"
    )
    assert len(calls) == (1 if source == "phase-only" else 0)
