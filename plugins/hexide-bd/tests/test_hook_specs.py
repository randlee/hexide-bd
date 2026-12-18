"""Run the released compiler stage against every Hexide hook specification."""

import json
from pathlib import Path

import pytest
from atm_bd.transaction_compiler import hook_stage

from hook_adapters import AdapterProfile, _normalise

ROOT = Path(__file__).parents[1]


def test_all_hook_spec_edges():
    profile = AdapterProfile()
    graphs, issues = hook_stage(profile, ROOT)
    assert len(graphs) == 5
    assert {graph["path"] for graph in graphs} == set(profile.hook_adapters())
    assert issues == [], json.dumps(issues, indent=2)


@pytest.mark.parametrize(
    "reply,expected",
    [
        (
            {"result": "handled", "atm-action": [{"command": "task.close"}]},
            {"result": "handled", "error": None, "actions": ["task.close"]},
        ),
        (
            {"result": "refused", "message": "FIX_EVIDENCE: invalid sha"},
            {"result": "refused", "error": "FIX_EVIDENCE", "actions": []},
        ),
        (
            {"result": "refused", "message": "CACHE_UNAVAILABLE: offline"},
            {"result": "refused", "error": "CACHE_UNAVAILABLE", "actions": []},
        ),
        (
            {"result": "pass-through", "error": "REQUEST_INVALID"},
            {"result": "pass-through", "error": "REQUEST_INVALID", "actions": []},
        ),
        (
            {"result": "action", "actions": ["bd.close"]},
            {"result": "action", "error": None, "actions": ["bd.close"]},
        ),
    ],
)
def test_hexide_adapter_normalizes_wire_replies(reply, expected):
    assert _normalise(reply) == expected
