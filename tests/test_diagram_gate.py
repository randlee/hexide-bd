"""The judge exits zero for a negative verdict; automation must still fail."""

import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "diagram_check", Path(__file__).parents[1] / "scripts/diagram-check/check.py"
)
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


def result():
    return {
        "success": True,
        "data": {
            "records": [{"id": record, "pass": True} for record in CHECK.RECORDS],
            "failed": [],
            "not_judged": [],
        },
    }


def test_complete_positive_verdict_passes():
    assert CHECK.verdict(result()) == 0


def test_negative_edge_verdict_fails_even_when_command_succeeds():
    envelope = result()
    envelope["data"]["records"][0]["pass"] = False
    envelope["data"]["failed"] = [{"id": "ADR-HXB-0003.m1.e1", "choice": "no"}]
    assert CHECK.verdict(envelope) == 1


@pytest.mark.parametrize("failure", ["missing", "not_judged", "error"])
def test_incomplete_or_failed_judgment_never_passes(failure):
    envelope = result()
    if failure == "missing":
        envelope["data"]["records"].pop()
    elif failure == "not_judged":
        envelope["data"]["not_judged"] = [CHECK.RECORDS[0]]
    else:
        envelope = {"success": False, "error": {"code": "INPUT.MALFORMED"}}
    assert CHECK.verdict(envelope) == 2
