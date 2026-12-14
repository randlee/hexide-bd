"""The report schema describes cancellation entries in retrospectives."""

import json
from pathlib import Path


def test_retrospective_schema_declares_cancelled_beads():
    schema = json.loads(
        (Path(__file__).parents[1] / "references/hexide-report.schema.json").read_text()
    )
    cancelled = schema["properties"]["retrospective"]["properties"]["cancelled"]
    assert cancelled["type"] == "array"
    assert cancelled["items"]["type"] == "object"
    assert set(cancelled["items"]["required"]) == {"id", "reason"}
    for key in ("id", "reason"):
        assert cancelled["items"]["properties"][key]["type"] == "string"
        assert cancelled["items"]["properties"][key]["minLength"] == 1
