"""The hexide-plan formula renders the planning walk-through (hexide-bd#349)."""

import json
import subprocess
import tomllib
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1]
FORMULA = PLUGIN / "bases/hexide-bd-base/formulas/hexide-plan.formula.toml.j2"


def render(tmp_path, waves, **extra):
    # bead render, not plain render: only the bead path escapes TOML (sc-compose#1290).
    template = tmp_path / "plan.formula.toml.j2"
    template.write_text(FORMULA.read_text())
    out = tmp_path / "plan.formula.toml"
    request = tmp_path / "request.json"
    values = {
        "phase": "e",
        "branch": "plan/phase-e",
        "base_commit": "a" * 40,
        "phase_lead": "lead",
        "architect": "arch",
        "waves": waves,
        **extra,
    }
    request.write_text(
        json.dumps(
            {
                "schema": "sc-compose/beads/v1",
                "operation": "render",
                "working_directory": str(tmp_path),
                "template": str(template),
                "rendered_formula": str(out),
                "compose_variables": values,
                "bead_variables": {},
            }
        )
    )
    subprocess.run(
        ["sc-compose", "bead", "render", "--strict", "--request", str(request)],
        capture_output=True,
        check=True,
    )
    return {step["id"]: step for step in tomllib.loads(out.read_text())["steps"]}


@pytest.mark.parametrize("waves", [[1], [1, 2, 3]])
def test_chain(tmp_path, waves):
    steps = render(tmp_path, waves)
    designs = [f"plan_wave_{w}_design" for w in waves]
    assert list(steps) == [
        "plan_skeleton",
        "plan_records",
        "plan_records_pass_1",
        "plan_records_pass_2",
        "plan_records_pass_3",
        *designs,
        "plan_wave_cut",
    ]
    assert "needs" not in steps["plan_skeleton"]
    assert steps["plan_records"]["needs"] == ["plan_skeleton"]
    assert steps["plan_records_pass_2"]["needs"] == ["plan_records_pass_1"]
    assert all(steps[d]["needs"] == ["plan_records_pass_3"] for d in designs)
    assert steps["plan_wave_cut"]["needs"] == designs


def test_extra_pass_rewires_design(tmp_path):
    steps = render(tmp_path, [1, 2], record_passes=[1, 2, 3, 4])
    assert steps["plan_records_pass_4"]["needs"] == ["plan_records_pass_3"]
    assert all(
        steps[f"plan_wave_{w}_design"]["needs"] == ["plan_records_pass_4"]
        for w in (1, 2)
    )


def test_pass_count_and_templates(tmp_path):
    steps = render(tmp_path, [1], record_passes=[1])
    assert steps["plan_wave_1_design"]["needs"] == ["plan_records_pass_1"]
    for step in steps.values():
        assert (PLUGIN / step["metadata"]["template"]).is_file()
        assert step["metadata"]["base_commit"] == "a" * 40
