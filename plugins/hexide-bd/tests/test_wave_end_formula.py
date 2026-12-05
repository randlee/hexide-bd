"""Preview both wave formulas through the shared compose API, without a beads DB."""

import json
import shutil
import tomllib
from pathlib import Path

import pytest


FORMULAS = Path(__file__).parents[1] / "formulas"


@pytest.fixture
def repo(tmp_path):
    atm_bd = pytest.importorskip("atm_bd")
    if not hasattr(atm_bd, "compose"):
        pytest.skip("atm-bd compose API is not installed")
    if not shutil.which("sc-compose"):
        pytest.skip("sc-compose 1.9.0 is required")
    shutil.copytree(FORMULAS, tmp_path / "formulas")
    (tmp_path / ".beads").mkdir()
    fake = tmp_path / "bd-fake"
    fake.write_text("""#!/usr/bin/env python3
import json, pathlib, sys, tomllib
args = sys.argv[1:]
if args[0] == "cook":
    data = tomllib.loads(pathlib.Path(args[1]).read_text())
    print(json.dumps(data))
elif args[0] == "show":
    print(json.dumps([{"id": "phase-1"}]))
elif args[0] == "where":
    print(json.dumps({"path": str(pathlib.Path.cwd() / ".beads")}))
else:
    print("{}")
""")
    fake.chmod(0o755)
    return tmp_path, fake


def preview(repo, name, variables, *, parent=None):
    from atm_bd import compose, relations

    root, fake = repo
    request = {
        "template": f"formulas/{name}.formula.toml.j2",
        "formula_name": name,
        "compose_variables": variables,
        "bead_variables": {},
        "bd_executable": str(fake),
        "relations": relations(root / f"formulas/{name}.relations.json", variables),
    }
    operation = "pour"
    if parent:
        operation = "attach"
        request.update(parent=parent, ref="wave_end")
    graph = compose(operation, request, root, preview=True)
    stem = f"{parent}.wave_end.{name}" if parent else name
    rendered = tomllib.loads((root / f".atm-bd/pour/{stem}.formula.toml").read_text())
    return graph, {step["id"]: step for step in rendered["steps"]}


def test_wave_preview_has_independent_work(repo):
    variables = {
        "phase": "p9",
        "wave": "1",
        "branch": "wave/1",
        "worktree": "/tmp/work",
        "base_commit": "abc123",
        "work": [
            {
                "id": "one",
                "title": "First",
                "description": "First work",
                "assignee": "dev1",
            },
            {
                "id": "two",
                "title": "Second",
                "description": "Second work",
                "assignee": "dev2",
            },
        ],
    }
    graph, steps = preview(repo, "hexide-wave", variables)
    assert {n["step"] for n in graph["nodes"] if n["step"]} == {"one", "two"}
    assert steps["one"]["assignee"] == "dev1"
    assert steps["one"]["labels"] == ["stage:dev", "phase-p9"]
    assert steps["one"]["metadata"] == {
        "phase": "p9",
        "wave": "1",
        "branch": "wave/1",
        "worktree": "/tmp/work",
        "base_commit": "abc123",
    }
    assert not any(e["type"] == "blocks" for e in graph["edges"])


def test_wave_preview_preserves_explicit_work_dependencies(repo):
    variables = {
        "phase": "p9",
        "wave": "1",
        "branch": "wave/1",
        "worktree": "/tmp/work",
        "base_commit": "abc123",
        "work": [
            {
                "id": "contract",
                "title": "Contract",
                "description": "Contract",
                "assignee": "dev1",
            },
            {
                "id": "consumer",
                "title": "Consumer",
                "description": "Consumer",
                "assignee": "dev2",
                "needs": ["contract"],
            },
        ],
    }
    graph, steps = preview(repo, "hexide-wave", variables)
    assert steps["consumer"]["needs"] == ["contract"]
    assert ("step:consumer", "step:contract", "blocks") in {
        (edge["from"], edge["to"], edge["type"]) for edge in graph["edges"]
    }


def test_wave_end_preview_contains_every_mandatory_review(repo):
    variables = {
        "mode": "aggressive",
        "wave": "1",
        "quality": "quality-mgr",
        "reduce": "core:20",
        "base_commit": "abc123",
        "frozen_commit": "def456",
        "reviewer": "senary",
        "architect": "arch",
        "report_bead": "findings",
    }
    graph, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    assert {n["step"] for n in graph["nodes"] if n["step"]} == {
        "quality_wave_review",
        "hexide_wave_review",
        "hexide_wave_triage",
    }
    assert steps["hexide_wave_review"]["title"] == "hexide-wave-review"
    assert steps["hexide_wave_review"]["assignee"] == "senary"
    assert steps["hexide_wave_review"]["labels"] == ["stage:review"]
    common = {
        "base_commit": "abc123",
        "frozen_commit": "def456",
        "report_bead": "findings",
    }
    assert steps["hexide_wave_review"]["metadata"] == {
        **common,
        "mode": "aggressive",
        "reduce": "core:20",
    }
    assert steps["quality_wave_review"]["metadata"] == {
        **common,
        "wave_end_role": "quality-wave-review",
        "wave": "1",
        "mode": "aggressive",
    }
    assert steps["hexide_wave_triage"]["metadata"] == {
        **common,
        "wave_end_role": "triage",
        "mode": "aggressive",
    }
    import subprocess

    context = {
        **variables,
        **steps["hexide_wave_triage"]["metadata"],
        "task_id": "triage",
        "worktree_path": "/wave",
        "phase_lead": "lead",
    }
    variables_file = repo[0] / "triage-vars.json"
    variables_file.write_text(json.dumps(context))
    rendered = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(FORMULAS.parent / "references/architect-triage-assignment.xml.j2"),
            "--var-file",
            str(variables_file),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Create each kept reviewer finding bead" in rendered.stdout
    assert "Use the reviewer's existing finding beads" not in rendered.stdout
    assert steps["quality_wave_review"]["assignee"] == "quality-mgr"
    assert steps["quality_wave_review"]["labels"] == ["stage:qa"]
    assert steps["hexide_wave_triage"]["assignee"] == "arch"
    assert steps["hexide_wave_triage"]["needs"] == [
        "hexide_wave_review",
        "quality_wave_review",
    ]
    edges = {(e["from"], e["to"], e["type"]) for e in graph["edges"]}
    assert (
        "phase-1.wave_end-hexide_wave_triage",
        "phase-1.wave_end-hexide_wave_review",
        "blocks",
    ) in edges
    assert (
        "phase-1.wave_end-hexide_wave_triage",
        "phase-1.wave_end-quality_wave_review",
        "blocks",
    ) in edges


def test_reviewer_uses_verbatim_aggressive_method():
    text = (FORMULAS.parent / "agents/hexide-bd-reviewer-aggressive.md").read_text()
    assert "Hunt for excess in every crate in scope" in text
    assert "`VALIDATION.INPUT`: a missing input" in text


@pytest.mark.parametrize(
    ("name", "overrides", "message"),
    [
        ("hexide-wave", {"wave": "x"}, "invalid float literal"),
        ("hexide-wave", {"wave": "0"}, "wave_must_be_a_positive_integer"),
        ("hexide-wave-end", {"wave": "x"}, "invalid float literal"),
        (
            "hexide-wave-end",
            {"mode": "bogus"},
            "mode_must_be_aggressive_normal_or_conservative",
        ),
    ],
)
def test_invalid_wave_or_mode_refuses(repo, name, overrides, message):
    from atm_bd import ComposeRefusal

    variables = {
        "phase": "p9",
        "wave": "1",
        "branch": "b",
        "worktree": "/tmp/w",
        "base_commit": "base",
        "work": [],
        "mode": "normal",
        "quality": "qa",
        "reduce": "",
        "frozen_commit": "frozen",
        "reviewer": "reviewer",
        "architect": "architect",
        "report_bead": "findings",
        **overrides,
    }
    with pytest.raises(ComposeRefusal) as error:
        preview(
            repo, name, variables, parent="phase-1" if name.endswith("end") else None
        )
    assert error.value.code == "BEADS_RENDER_FAILED"
    assert message in str(error.value)


def test_changed_wave_repour_returns_controlled_graph_delta(tmp_path):
    """Use the abd-ye4.96 runner seam agreed with ab-lead for repour."""
    atm_bd = pytest.importorskip("atm_bd")
    if not hasattr(atm_bd, "compose"):
        pytest.skip("atm-bd compose API is not installed")
    from atm_bd import compose

    previous = {"one", "retired"}
    revised_work = [
        {"id": "one", "title": "Revised", "description": "Updated", "assignee": "dev1"},
        {"id": "two", "title": "Added", "description": "New", "assignee": "dev2"},
    ]
    graph = {
        "ids": {"one": "wave-1.one", "two": "wave-1.two"},
        "nodes": [
            {"id": "wave-1.one", "step": "one", "action": "updated"},
            {"id": "wave-1.two", "step": "two", "action": "created"},
            {"id": "wave-1.retired", "step": "retired", "action": "retained"},
        ],
        "changes": [
            {"change": "add_node", "step": "two"},
            {
                "change": "mark_removed_node",
                "bead": "wave-1.retired",
                "status": "open",
                "remove_command": "bd delete -- wave-1.retired",
            },
            {
                "change": "field_change",
                "bead": "wave-1.one",
                "status": "open",
                "field": "title",
                "before": "Original",
                "after": "Revised",
            },
        ],
        "edges": [
            {
                "from": "wave-1.two",
                "to": "wave-1.one",
                "type": "blocks",
                "action": "added",
            }
        ],
    }
    calls = []

    def runner(args, cwd, timeout):
        calls.append(args)
        if args == ["sc-compose", "--version"]:
            return 0, "sc-compose 1.9.0\n", ""
        assert args[:3] == ["sc-compose", "bead", "repour"]
        request = json.loads(Path(args[4]).read_text())
        assert request["parent"] == "wave-1"
        assert request["operation"] == "repour"
        assert request["pour_authorization"] == "CreatePersistentBeads"
        assert request["compose_variables"]["work"] == revised_work
        assert {work["id"] for work in revised_work} != previous
        return 0, json.dumps({"payload": {"outcome": "succeeded", "graph": graph}}), ""

    result = compose(
        "repour",
        {
            "template": "formulas/hexide-wave.formula.toml.j2",
            "formula_name": "hexide-wave",
            "parent": "wave-1",
            "compose_variables": {"work": revised_work},
            "bead_variables": {},
            "relations": [],
        },
        tmp_path,
        runner=runner,
    )
    assert {(node["step"], node["action"]) for node in result["nodes"]} == {
        ("one", "updated"),
        ("two", "created"),
        ("retired", "retained"),
    }
    assert result["edges"] == graph["edges"]
    assert {change["change"] for change in result["changes"]} == {
        "add_node",
        "mark_removed_node",
        "field_change",
    }
    assert len(calls) == 2
