"""QA close contracts beyond the generic hook spec outcome checks."""

import json
from types import SimpleNamespace

import pytest
from atm_bd_types import HookReply as Reply

from test_hexide_close_dispatch import execute
import test_hexide_close_dispatch as harness

qa = harness.close.qa


def test_dev_route_never_calls_qa_handler(tmp_path, monkeypatch):
    """Keep the call-boundary assertion beyond the route.dev spec outcome."""
    monkeypatch.setattr(qa, "handle", lambda *a: pytest.fail("QA close ran"))
    monkeypatch.setattr(harness.close.dev, "handle", lambda *a: Reply.not_applicable())
    reply, _ = execute(tmp_path, stage="dev")
    assert reply["result"] == "not-applicable"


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
