"""Phase and type contracts for the router's rendered task messages."""

import json
import re
import shlex
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

REFERENCES = Path(__file__).resolve().parents[1] / "references"
ASSIGNMENTS = {
    "architect-final-review": "final-review",
    "architect-hotfix-finalize": "hotfix-finalize",
    "architect-hotfix-plan": "hotfix-plan",
    "architect-triage": "triage",
    "dev": "dev",
    "findings-audit": "findings-audit",
    "hexide-retrospective": "retrospective",
    "land": "land",
    "plan-records": "plan",
    "plan-records-pass": "plan",
    "plan-skeleton": "plan",
    "plan-wave-cut": "plan",
    "plan-wave-design": "plan",
    "qa-plan-review": "qa",
    "quality-wave-review": "qa",
    "review": "review",
}
TYPES = {
    f"{name}-assignment.xml.j2": f"{kind}-assignment"
    for name, kind in ASSIGNMENTS.items()
}
TYPES.update(
    {
        "dev-fixed.md.j2": "dev-close",
        "dev-not-reproducible.md.j2": "dev-close",
        "qa-close.md.j2": "qa-close",
        "findings-audit-close.md.j2": "findings-audit-close",
        "report-close.md.j2": "report-close",
        "task-start.md.j2": "task-start",
        "task-refused.md.j2": "task-refused",
    }
)
PHASE = "controlled-phase"
TASK = "hxd-phase-controlled-phase.wave2-test"


def metadata(name):
    return yaml.safe_load((REFERENCES / name).read_text().split("---", 2)[1])


def render(name, values, tmp_path):
    variables = tmp_path / "vars.json"
    variables.write_text(json.dumps(values))
    return subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--unknown-var-mode",
            "error",
            "--root",
            str(REFERENCES),
            "--file",
            str(REFERENCES / name),
            "--var-file",
            str(variables),
        ],
        check=False,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )


@pytest.mark.parametrize("name,expected_type", TYPES.items())
def test_phase_and_type_render(name, expected_type, tmp_path):
    data = metadata(name)
    assert "phase" in data["required_variables"]
    assert data["metadata"]["type"] == expected_type
    values = dict(data["metadata"]["examples"]["default"], phase=PHASE)
    if "task_id" in data["required_variables"]:
        values["task_id"] = TASK
    result = render(name, values, tmp_path)
    assert result.returncode == 0, result.stderr
    assert PHASE in result.stdout
    if name.endswith(".xml.j2"):
        root = ET.fromstring(result.stdout)
        assert root.findtext("phase") == PHASE
        start = next(
            step.text
            for step in root.findall(".//step")
            if "atm task start" in (step.text or "")
        )
        assert f'atm task start {TASK} --template "' in start
        assert "/task-start.md.j2" in start
        for payload in re.findall(r"printf '%s\\n' '([^']+)'", result.stdout):
            assert json.loads(payload)["phase"] == PHASE
    elif name == "task-start.md.j2":
        assert result.stdout.strip() == f"Started {TASK} in phase {PHASE}."
    elif name == "task-refused.md.j2":
        assert values["reason"] in result.stdout


@pytest.mark.parametrize("name", TYPES)
def test_phase_is_required(name, tmp_path):
    values = dict(metadata(name)["metadata"]["examples"]["default"])
    values.pop("phase")
    result = render(name, values, tmp_path)
    assert result.returncode != 0
    assert "phase" in result.stderr + result.stdout


@pytest.mark.parametrize("name", ["dev", "qa-plan-review", "quality-wave-review"])
def test_refusal_command_renders_typed_reason(name, tmp_path):
    filename = f"{name}-assignment.xml.j2"
    values = dict(metadata(filename)["metadata"]["examples"]["default"], phase=PHASE)
    result = render(filename, values, tmp_path)
    assert result.returncode == 0, result.stderr
    root = ET.fromstring(result.stdout)
    text = root.find(".//step[@id='refused']").text
    command = text.split("```", 2)[1].strip()
    payload, close = command.split(" | ", 1)
    variables = json.loads(shlex.split(payload)[2])
    assert variables == {"phase": PHASE, "reason": "<refusal or cancellation reason>"}
    assert " refused --template " in close
    assert "/task-refused.md.j2" in close
    rendered = render("task-refused.md.j2", variables, tmp_path)
    assert rendered.returncode == 0, rendered.stderr
    assert variables["reason"] in rendered.stdout
    assert "`cancelled`" in text
