"""Exercise the draft QA close diagram with controlled hook inputs."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from atm_bd_types import HookReply as Reply
import yaml

from test_hexide_close_dispatch import execute
import test_hexide_close_dispatch as harness

ROOT = Path(__file__).parents[1]
qa = harness.close.qa
DIAGRAM = yaml.safe_load((ROOT / "diagrams/qa-close.yaml").read_text())
FINDING = ROOT / "tests/fixtures/bd-show-finding.json"
EDGES = [edge for node in DIAGRAM["decisions"] for edge in node["edges"]]


@pytest.mark.parametrize("edge", EDGES, ids=lambda edge: edge["id"])
def test_qa_diagram_edges(tmp_path, monkeypatch, edge):
    scenario = {**DIAGRAM["baseline"], **edge.get("given", {})}
    if edge["id"] == "claim.no":
        scenario["request"] = "refused"
    finding = {"code": "RBP-003", "id": "p-1", "blocking": True}
    findings = [] if scenario["findings"] == "none" else [finding]
    original = harness.envelope

    def envelope(values):
        request = original(values)
        request["request"]["message_source"] = {
            "Template": {
                "canonical_template_path": "qa-close.j2",
                "canonical_template_root": ".",
                "raw_file_bytes": [],
                "var_file_values": {},
                "explicit_values": {"findings": [{"id": f["id"]} for f in findings]},
                "environment_values": {},
            }
        }
        return request

    real_read = qa.read

    def read(*args, **kwargs):
        if args[:3] == ("bd", "show", "p-1"):
            record = json.loads(FINDING.read_text())[0]  # real bd show --json
            record["id"] = "p-1"  # bd show returns the requested id
            if scenario["findings"] != "closed":
                record["status"] = "open"
            if scenario["findings"] == "not-poured":
                record["labels"].remove("stage:finding")
            return [record]
        result = real_read(*args, **kwargs)
        if args[:2] == ("bd", "show"):
            result[0]["metadata"]["wave"] = "1"
        return result

    monkeypatch.setattr(qa, "read", read)
    monkeypatch.setattr(harness, "envelope", envelope)
    stage = {"dev-fix": "dev", "findings-audit": "findings-audit"}.get(
        scenario["route"], "qa"
    )
    if stage == "dev":  # the single match sends dev/fix beads to dev_fix_task_close
        monkeypatch.setattr(qa, "handle", lambda *a: pytest.fail("QA close ran"))
        monkeypatch.setattr(
            harness.close.dev, "handle", lambda *a: Reply.not_applicable()
        )
    reply, _ = execute(tmp_path, scenario, stage=stage)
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


@pytest.mark.parametrize("status", ["closed", "open"])
def test_unpoured_findings_refused_before_bead_check(tmp_path, monkeypatch, status):
    original = harness.envelope

    def envelope(values):
        payload = original(values)
        payload["request"]["message_source"] = {
            "Template": {
                "canonical_template_path": "qa-close.j2",
                "canonical_template_root": ".",
                "raw_file_bytes": [],
                "var_file_values": {},
                "explicit_values": {"findings": [{"id": "p-missing"}]},
                "environment_values": {},
            }
        }
        return payload

    real_read = qa.read

    def read(*args, **kwargs):
        if args[:3] == ("bd", "show", "missing"):
            raise qa.BeadNotFound()
        result = real_read(*args, **kwargs)
        result[0]["metadata"]["wave"] = "1"
        return result

    monkeypatch.setattr(harness, "envelope", envelope)
    monkeypatch.setattr(qa, "read", read)
    reply, _ = execute(tmp_path, {"bead": status, "claim": "caller"}, stage="qa")
    assert reply["message"].startswith("FINDINGS_NOT_POURED:")


@pytest.mark.parametrize(
    "source",
    [
        {"Inline": "no template"},
        {"Template": {"explicit_values": {"findings": "x"}}},
        {"Template": {"explicit_values": {"findings": [{"id": ""}]}}},
        {"Template": {"explicit_values": {"findings": [{"code": "RBP-1"}]}}},
    ],
)
def test_qa_close_rejects_invalid_findings_schema(source):
    from atm_bd_types import Refusal

    class Req:
        task_id = "bo-3"

    refusal = qa.verify_qa_findings(Req(), {"request": {"message_source": source}}, ".")
    assert isinstance(refusal, Refusal) and "REQUEST_INVALID" in repr(refusal)


def test_findings_read_in_one_bd_show():
    """40 findings are one bd show call (hxd-bu7p: 40 calls took 4.2 s > 2.5 s)."""
    from atm_bd_types import Refusal

    class Req:
        task_id = "bo-3"

    ids = [f"f-{n}" for n in range(40)]
    poured = set(ids[:38])  # f-38 never poured, f-39 not a finding
    calls = []

    def runner(args, **kwargs):
        calls.append(tuple(args))
        beads = [
            {"id": i, "labels": ["stage:finding"] if i in poured else []}
            for i in args[2:-1]
            if i != "f-38"  # bd omits an id it cannot find
        ]
        return SimpleNamespace(returncode=0, stdout=json.dumps(beads), stderr="")

    values = {"findings": [{"id": i} for i in ids]}
    source = {"Template": {"explicit_values": values}}
    refusal = qa.verify_qa_findings(
        Req(), {"request": {"message_source": source}}, ".", runner
    )
    assert calls == [("bd", "show", *ids, "--json")]
    assert isinstance(refusal, Refusal)
    assert (
        "f-38" in repr(refusal)
        and "f-39" in repr(refusal)
        and "f-37" not in repr(refusal)
    )


def test_no_finding_exists_is_not_poured():
    from atm_bd_types import Refusal

    class Req:
        task_id = "bo-3"

    def runner(args, **kwargs):  # real bd: exit 1 when none of the ids exist
        out = '{"error": "no issues found matching the provided IDs"}'
        return SimpleNamespace(returncode=1, stdout=out, stderr="")

    source = {
        "Template": {"explicit_values": {"findings": [{"id": "x-1"}, {"id": "x-2"}]}}
    }
    refusal = qa.verify_qa_findings(
        Req(), {"request": {"message_source": source}}, ".", runner
    )
    assert isinstance(refusal, Refusal) and "FINDINGS_NOT_POURED" in repr(refusal)
