"""Retrospective cancellation entries obey the published report schema."""

import json
from pathlib import Path

import jsonschema
import pytest


def test_cancelled_bead_requires_reason():
    schema = json.loads(
        (Path(__file__).parents[1] / "references/hexide-report.schema.json").read_text()
    )
    panel = {
        "reviewer": "architect",
        "mode": "retrospective",
        "scope": ["repo"],
        "frozen_head": "a" * 40,
        "crates": [],
        "findings": [],
        "net_line_delta": 0,
        "retrospective": {
            "went_sideways": "none",
            "helped": "tests",
            "real_issues": "none",
            "recommendations": "none",
            "beads": [],
            "cancelled": [{"id": "hxd-123", "reason": "superseded"}],
        },
    }
    jsonschema.validate(panel, schema)
    del panel["retrospective"]["cancelled"][0]["reason"]
    with pytest.raises(jsonschema.ValidationError, match="reason"):
        jsonschema.validate(panel, schema)
