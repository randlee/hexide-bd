"""Render close bodies and timeout instructions with controlled sample values."""

import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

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
CERTIFY = f"I certify bead {BEAD} is closed"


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
        "phase": "d",
        "fixed": SHA,
        "not_reproducible": "Controlled fixture does not reproduce the finding",
        "findings": [],
        "report": "https://github.com/randlee/hexide-bd/pull/313",
        "identity": "senary",
        "team": "hexide-bd",
    }
    if name == "dev-fixed.md.j2":
        values["gates"] = [{"command": "uv run pytest -q", "sha": SHA, "exit": 0}]
    if certified:
        values["certify"] = CERTIFY
    body = render(name, values, tmp_path)
    assert (CERTIFY in body) == certified
    assert re.search(r"<[^>]+>", body) is None


@pytest.mark.parametrize("name", CLOSE_TEMPLATES)
def test_close_template_examples_use_sample_values(name):
    examples = frontmatter(name)["metadata"]["examples"]
    assert re.search(r"<[^>]+>", json.dumps(examples)) is None
    assert examples["self_certified"]["certify"] == CERTIFY
    assert (REFERENCES / name).read_text().count(
        "{% if certify %}{{ certify }}{% endif %}"
    ) == 1
    assert frontmatter(name)["defaults"]["certify"] == ""
    assert not any(key.startswith("certify_") for key in frontmatter(name)["defaults"])


@pytest.mark.parametrize("name", ASSIGNMENTS)
def test_timeout_acknowledgement_uses_rendered_task_id(name, tmp_path):
    values = dict(frontmatter(name)["metadata"]["examples"]["default"])
    values["task_id"] = BEAD
    values["templates"] = str(REFERENCES)
    body = render(name, values, tmp_path)
    timeout = ET.fromstring(body).find(".//step[@id='timeout']")
    assert timeout is not None
    text = "".join(timeout.itertext())
    assert CERTIFY in text
    assert f"{CERTIFY} at " not in text
    assert re.search(r"<[^>]+>", text) is None


def test_fixed_close_without_gates_is_refused(tmp_path):
    with pytest.raises(subprocess.CalledProcessError):
        render("dev-fixed.md.j2", {"phase": "d", "fixed": SHA}, tmp_path)
