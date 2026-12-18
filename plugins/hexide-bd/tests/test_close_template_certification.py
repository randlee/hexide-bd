"""Render close bodies and timeout instructions with controlled sample values."""

from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import json

import pytest
import yaml

REFERENCES = Path(__file__).resolve().parents[1] / "references"
CLOSE_TEMPLATES = (
    "dev-fixed.md.j2",
    "dev-not-reproducible.md.j2",
    "qa-close.md.j2",
    "findings-audit-close.md.j2",
    "report-close.md.j2",
)
ASSIGNMENTS = (
    "dev-assignment.xml.j2",
    "qa-plan-review-assignment.xml.j2",
    "quality-wave-review-assignment.xml.j2",
    "findings-audit-assignment.xml.j2",
)
SHA = "95bca8eff33f8894e745d49c2cb9feba227703d3"
BEAD = "hxd-phase-d.wave1-doc_fixes"
FORM = {
    "bead": BEAD,
    "bd_state": "closed",
    "commit": SHA,
    "pr": 313,
    "reason": "ATM_HOOK_TIMEOUT on close and one retry",
    "at": "2026-12-17T16:24:00-08:00",
    "acknowledgement": f"I certify {BEAD} is complete at {SHA}",
}


def frontmatter(name):
    return yaml.safe_load((REFERENCES / name).read_text().split("---", 2)[1])


def render(name, values, tmp_path):
    if name in CLOSE_TEMPLATES:
        metadata = frontmatter(name)
        declared = set(metadata.get("defaults", {})) | set(
            metadata.get("required_variables", [])
        )
        values = {key: value for key, value in values.items() if key in declared}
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
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


@pytest.mark.parametrize("name", CLOSE_TEMPLATES)
@pytest.mark.parametrize("certified", [False, True], ids=["plain", "self-certified"])
def test_close_template_renders_optional_certification(name, certified, tmp_path):
    values = {
        "fixed": SHA,
        "not_reproducible": "Controlled fixture does not reproduce the finding",
        "findings": [],
        "report": "https://github.com/randlee/hexide-bd/pull/313",
        "identity": "senary",
        "team": "hexide-bd",
    }
    if certified:
        values.update({f"certify_{key}": value for key, value in FORM.items()})
    body = render(name, values, tmp_path)
    assert ("## Self-certification" in body) == certified
    if certified:
        for value in FORM.values():
            assert str(value) in body
    assert re.search(r"<[^>]+>", body) is None


@pytest.mark.parametrize("name", CLOSE_TEMPLATES)
def test_close_template_examples_use_sample_values(name):
    examples = frontmatter(name)["metadata"]["examples"]
    assert re.search(r"<[^>]+>", json.dumps(examples)) is None
    assert (REFERENCES / name).read_text().count("{% if certify_commit %}") == 1


@pytest.mark.parametrize("name", ASSIGNMENTS)
def test_timeout_acknowledgement_uses_rendered_task_id(name, tmp_path):
    values = dict(frontmatter(name)["metadata"]["examples"]["default"])
    values["task_id"] = BEAD
    values["templates"] = str(REFERENCES)
    body = render(name, values, tmp_path)
    timeout = ET.fromstring(body).find(".//step[@id='timeout']")
    assert timeout is not None
    text = "".join(timeout.itertext())
    assert f"I certify {BEAD} is complete at " in text
    assert re.search(r"<[^>]+>", text) is None
