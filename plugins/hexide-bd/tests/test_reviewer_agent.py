"""Check the reviewer startup version stays in sync with its metadata."""

from pathlib import Path

import yaml


def test_aggressive_method_is_verbatim_run_source():
    import hashlib

    root = Path(__file__).parents[1]
    assert (
        hashlib.sha256((root / "agents/hexide-bd-reviewer.md").read_bytes()).hexdigest()
        == "ca2588edaf5f9d6c0d0d12d045e110f228e7c20ba86c3cc3b0a51df66d5873ed"
    )
    assert (
        hashlib.sha256(
            (root / "references/hexide-review-run-prompt.txt").read_bytes()
        ).hexdigest()
        == "a0123d0135edd543996b9b9dd9f7131ce7d2ff9b4afb194890b981aeef72ed82"
    )
    meta = yaml.safe_load(
        (root / "agents/hexide-bd-reviewer.md").read_text().split("---", 2)[1]
    )
    assert meta["version"] == "0.2.0"


def test_kept_reviewer_finding_creation_moves_to_triage_template():
    template = (
        Path(__file__).parents[1] / "references/architect-triage-assignment.xml.j2"
    )
    text = template.read_text()
    assert all(
        value in text
        for value in (
            "kept",
            "stage:finding",
            "metadata.reviewer=hexide-bd-reviewer",
            "metadata.finding_ref=",
        )
    )


import pytest


@pytest.mark.parametrize("output_path", ["", "/reports/pinned-review.json"])
def test_review_assignment_contains_pinned_inputs_and_output_only(
    tmp_path, output_path
):
    import json
    import shutil
    import subprocess
    import xml.etree.ElementTree as ET

    composer = shutil.which("sc-compose")
    if composer is None:
        pytest.skip("sc-compose required to render assignment")
    template = Path(__file__).parents[1] / "references/review-assignment.xml.j2"
    values = {
        "task_id": "review-1",
        "worktree_path": "/wave",
        "base_commit": "base",
        "frozen_commit": "pinned",
        "phase_lead": "lead",
        "mode": "aggressive",
        "reduce": ["core:20"],
        "scope": ["crates/core"],
        "consumers": ["/consumer"],
        "hexide_root": "/hexide",
        "report_bead": "findings",
        "output_path": output_path,
        "budgets": None,
    }
    variables = tmp_path / "vars.json"
    variables.write_text(json.dumps(values))
    rendered = subprocess.run(
        [
            composer,
            "render",
            "--strict",
            "--file",
            str(template),
            "--var-file",
            str(variables),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    task = ET.fromstring(rendered.stdout)
    inputs = json.loads(task.findtext("inputs"))
    assert task.findtext("agent") == "agents/hexide-bd-reviewer.md"
    assert task.find("launcher").get("model") == "sonnet"
    assert inputs["revision"] == "pinned" and inputs["base_commit"] == "base"
    assert inputs["scope"] == ["crates/core"] and inputs["consumers"] == ["/consumer"]
    assert inputs["budgets"] is None and inputs["builds_allowed"] is False
    assert task.findtext("output-path") == (
        output_path or "/wave/.atm-bd/reviews/review-1.json"
    )
    assert task.find("steps") is None


def test_launcher_enforces_sonnet_before_process_creation(tmp_path):
    import importlib.util
    import subprocess

    path = Path(__file__).parents[1] / "skills/hexide-bd/scripts/review.py"
    spec = importlib.util.spec_from_file_location("review_launcher", path)
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    with pytest.raises(ValueError, match="Review requires model=sonnet"):
        launcher.launch(
            tmp_path / "missing.xml",
            model="opus",
            runner=lambda *a, **k: pytest.fail("must refuse first"),
        )
    inputs = {
        "hexide_root": "/hexide",
        "worktree_path": "/source",
        "revision": "pinned",
        "scope": ["crates/core"],
        "consumers": ["/consumer"],
    }
    import json
    import xml.etree.ElementTree as ET

    task = ET.Element("atm-task")
    ET.SubElement(task, "launcher", model="sonnet")
    ET.SubElement(task, "inputs").text = json.dumps(inputs)
    ET.SubElement(task, "output-path").text = "/reports/core.json"
    assignment = tmp_path / "assignment.xml"
    ET.ElementTree(task).write(assignment)
    calls = []

    def runner(args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args, 0, "{}", "")

    assert launcher.launch(assignment, runner=runner) == "{}"
    args, kwargs = calls[0]
    assert args[args.index("--model") + 1] == "sonnet"
    agent = json.loads(args[args.index("--agents") + 1])["hexide-review"]
    assert agent["model"] == "sonnet"
    assert (
        agent["prompt"] == (launcher.ROOT / "agents/hexide-bd-reviewer.md").read_text()
    )
    assert json.dumps(launcher.prompt(inputs, Path("/reports/core.json"))) in args[-1]
    assert kwargs["cwd"] == "/source"
    task.find("launcher").set("model", "opus")
    ET.ElementTree(task).write(assignment)
    with pytest.raises(ValueError, match="Review requires model=sonnet"):
        launcher.launch(
            assignment, runner=lambda *a, **k: pytest.fail("must refuse first")
        )
