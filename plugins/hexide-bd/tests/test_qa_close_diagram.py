"""Exercise the draft QA close diagram with controlled hook inputs."""

import json
from pathlib import Path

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
    form = {"valid": harness.CERTIFIED, "malformed": {**harness.CERTIFIED, "pr": "x"}}
    certify = (
        {f"certify_{key}": value for key, value in form[scenario["certify"]].items()}
        if scenario["certify"] in form
        else {}
    )

    def envelope(values):
        request = original(values)
        request["request"]["message_source"] = {
            "Template": {
                "canonical_template_path": "qa-close.j2",
                "canonical_template_root": ".",
                "raw_file_bytes": [],
                "var_file_values": {},
                "explicit_values": {
                    "findings": "x"
                    if scenario["findings"] == "ill-typed"
                    else [{"id": f["id"]} for f in findings],
                    **certify,
                },
                "environment_values": {},
            }
        }
        return request

    record = json.loads(FINDING.read_text())[0]  # real bd show --json
    record.update(id="p-1", parent="bo-root")
    if (
        scenario["findings"] == "misplaced"
    ):  # filed under the QA bead, not the phase root
        record["parent"] = "bo-3"
    if scenario["findings"] != "closed":
        record["status"] = "open"
    if scenario["findings"] == "not-poured":
        record["labels"].remove("stage:finding")

    monkeypatch.setattr(harness, "envelope", envelope)
    stage = {"dev-fix": "dev", "findings-audit": "findings-audit"}.get(
        scenario["route"], "qa"
    )
    if stage == "dev":  # the single match sends dev/fix beads to dev_fix_task_close
        monkeypatch.setattr(qa, "handle", lambda *a: pytest.fail("QA close ran"))
        monkeypatch.setattr(
            harness.close.dev, "handle", lambda *a: Reply.not_applicable()
        )
    reply, _ = execute(tmp_path, scenario, stage=stage, finding_records=[record])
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

    monkeypatch.setattr(harness, "envelope", envelope)
    reply, _ = execute(
        tmp_path, {"bead": status, "claim": "caller"}, stage="qa", finding_records=[]
    )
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

    refusal = qa.verify_qa_findings(
        Req(), {"request": {"message_source": source}}, {}, "bo-root"
    )
    assert isinstance(refusal, Refusal) and "REQUEST_INVALID" in repr(refusal)


def test_findings_checked_from_the_one_bd_show():
    """40 findings come from the hook's one bd show (hxd-bu7p; Rand 16 Dec)."""
    from atm_bd_types import Refusal

    class Req:
        task_id = "bo-3"

    ids = [f"f-{n}" for n in range(40)]
    poured = set(ids[:38])  # f-38 never poured, f-39 not a finding
    records = {
        i: {
            "id": i,
            "parent": "bo-root",
            "labels": ["stage:finding"] if i in poured else [],
        }
        for i in ids
        if i != "f-38"
    }
    values = {"findings": [{"id": i} for i in ids]}
    envelope = {
        "request": {"message_source": {"Template": {"explicit_values": values}}}
    }
    assert qa.finding_ids(envelope) == ids
    refusal = qa.verify_qa_findings(Req(), envelope, records, "bo-root")
    assert isinstance(refusal, Refusal)
    assert (
        "f-38" in repr(refusal)
        and "f-39" in repr(refusal)
        and "f-37" not in repr(refusal)
    )
