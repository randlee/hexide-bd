"""Controlled checks of the wave-end formula's bead graph and variables."""

import tomllib
from pathlib import Path


FORMULA = Path(__file__).parents[1] / "formulas/hexide-wave-end.formula.toml"


def test_formula_declares_review_qa_and_dependent_triage():
    data = tomllib.loads(FORMULA.read_text())
    assert data["formula"] == "hexide-wave-end"
    assert data["vars"]["mode"]["enum"] == ["aggressive", "normal", "conservative"]
    steps = {step["id"]: step for step in data["steps"]}
    assert set(steps) == {
        "hexide-wave-review",
        "quality-wave-review",
        "hexide-wave-triage",
    }
    assert steps["hexide-wave-review"]["labels"] == ["stage:review"]
    assert steps["quality-wave-review"]["labels"] == ["stage:qa"]
    assert steps["hexide-wave-triage"]["labels"] == ["stage:review"]
    assert steps["hexide-wave-triage"]["needs"] == [
        "hexide-wave-review",
        "quality-wave-review",
    ]
    assert steps["hexide-wave-review"]["metadata"]["reduce"] == "{{reduce}}"
    assert steps["hexide-wave-review"]["metadata"]["mode"] == "{{mode}}"
    assert steps["quality-wave-review"]["assignee"] == "{{quality}}"
    assert steps["hexide-wave-triage"]["metadata"]["wave_end_role"] == "triage"
    assert all(
        "{{base_commit}}" in step["description"]
        and "{{frozen_commit}}" in step["description"]
        for step in steps.values()
    )


def test_controlled_vars_reach_assignment_fields():
    data = tomllib.loads(FORMULA.read_text())
    values = {
        "mode": "aggressive",
        "wave": "1",
        "quality": "quality-mgr",
        "reduce": "core:20,api:10",
        "base_commit": "abc",
        "frozen_commit": "def",
        "reviewer": "reviewer",
        "architect": "architect",
        "report_bead": "findings",
    }

    def render(value):
        if isinstance(value, str):
            for key, replacement in values.items():
                value = value.replace("{{" + key + "}}", replacement)
            return value
        if isinstance(value, dict):
            return {key: render(item) for key, item in value.items()}
        if isinstance(value, list):
            return [render(item) for item in value]
        return value

    steps = {step["id"]: render(step) for step in data["steps"]}
    assert steps["hexide-wave-review"]["assignee"] == "reviewer"
    assert steps["hexide-wave-review"]["metadata"]["report_bead"] == "findings"
    assert steps["hexide-wave-review"]["metadata"]["mode"] == "aggressive"
    assert steps["hexide-wave-review"]["metadata"]["reduce"] == "core:20,api:10"
    assert steps["hexide-wave-triage"]["assignee"] == "architect"
    assert steps["hexide-wave-triage"]["needs"] == [
        "hexide-wave-review",
        "quality-wave-review",
    ]
    assert all(step["metadata"]["frozen_commit"] == "def" for step in steps.values())


def test_reviewer_requires_reduce_for_aggressive_mode():
    reviewer = FORMULA.parents[1] / "agents/hexide-bd-reviewer.md"
    text = reviewer.read_text()
    assert "`--aggressive` has an empty `reduce`" in text
    assert "refuse with `VALIDATION.INPUT`" in text
