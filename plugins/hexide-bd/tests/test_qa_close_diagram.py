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
            poured = scenario["findings"] == "poured" and scenario["route"] == "qa"
            parent = "bo-3" if poured else "other"  # audited findings are not children
            return [
                {
                    "id": "p-1",
                    "status": "closed" if scenario["findings"] == "closed" else "open",
                    "labels": ["stage:finding"],
                    "dependencies": [{"type": "parent-child", "depends_on_id": parent}],
                }
            ]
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
