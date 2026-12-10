"""Preview both wave formulas through the shared compose API, without a beads DB."""

import json
import shutil
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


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
    requested = args[args.index("--") + 1:] if "--" in args else args[1:]
    print(json.dumps([{"id": ident} for ident in requested if ident in ("phase-1", "dev-1", "dev-2", "work")]))
elif args[0] == "where":
    print(json.dumps({"path": str(pathlib.Path.cwd() / ".beads")}))
else:
    print("{}")
""")
    fake.chmod(0o755)
    return tmp_path, fake


def assert_compiles(steps):
    """Each poured bead's template renders with its own metadata (sc-compose)."""
    import subprocess
    import tempfile

    for name, step in steps.items():
        values = {**step["metadata"], "task_id": name}
        with tempfile.NamedTemporaryFile("w", suffix=".json") as var_file:
            json.dump(values, var_file)
            var_file.flush()
            check = ["sc-compose", "validate", "--file"]
            check += [str(ROOT / values["template"]), "--var-file", var_file.name]
            result = subprocess.run(
                check + ["--check-render", "--strict"], capture_output=True, text=True
            )
        assert result.returncode == 0, f"{name}: {result.stdout}{result.stderr}"


def preview(
    repo, name, variables, *, parent=None, extra_relations=None, ref="wave_end"
):
    from atm_bd import compose, relations

    root, fake = repo
    variables = {
        "phase": "p9",
        "branch": "wave/1",
        "phase_lead": "lead",
        **variables,
    }
    request = {
        "template": f"formulas/{name}.formula.toml.j2",
        "formula_name": name,
        "compose_variables": variables,
        "bead_variables": {},
        "bd_executable": str(fake),
        "relations": extra_relations
        if extra_relations is not None
        else relations(root / f"formulas/{name}.relations.json", variables),
    }
    operation = "pour"
    if parent:
        operation = "attach"
        request.update(parent=parent, ref=ref)
    graph = compose(operation, request, root, preview=True)
    stem = f"{parent}.{ref}.{name}" if parent else name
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
    assert steps["one"]["metadata"]["template"] == "references/dev-assignment.xml.j2"
    assert_compiles(steps)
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
        "hexide_wave_review_1",
        "hexide_wave_triage",
        "hexide_wave_report",
    }
    assert steps["hexide_wave_review_1"]["title"] == "hexide-wave-review crates/core"
    assert steps["hexide_wave_review_1"]["assignee"] == "senary"
    assert steps["hexide_wave_review_1"]["labels"] == ["stage:review", "phase-p9"]
    common = {
        "phase": "p9",
        "branch": "wave/1",
        "base_commit": "abc123",
        "frozen_commit": "def456",
        "report_bead": "findings",
    }
    review = steps["hexide_wave_review_1"]["metadata"]
    assert common.items() <= review.items()
    assert review["template"] == "references/review-assignment.xml.j2"
    assert review["reduce"] == review["scope"] == ["crates/core"]
    quality = steps["quality_wave_review"]["metadata"]
    assert quality["template"] == "references/quality-wave-review-assignment.xml.j2"
    assert quality["wave_end_role"] == "quality-wave-review"
    triage = steps["hexide_wave_triage"]["metadata"]
    assert triage["template"] == "references/architect-triage-assignment.xml.j2"
    assert triage["report_requires"] == [
        "triage",
        "overages",
        "limit_changes",
        "summary",
    ]
    assert_compiles(steps)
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
    assert "Create every reviewer removal finding bead" in rendered.stdout
    assert "Use the reviewer's existing finding beads" not in rendered.stdout
    assert "bd dep add <sprint> <fix>` (blocks)" in rendered.stdout
    assert "a non-blocking fix gets `related` only" in rendered.stdout
    context.update(steps["quality_wave_review"]["metadata"], reviewers=["qa"])
    variables_file.write_text(json.dumps(context))
    quality_rendered = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(FORMULAS.parent / "references/quality-wave-review-assignment.xml.j2"),
            "--var-file",
            str(variables_file),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Full QA runs once per wave" in quality_rendered.stdout
    assert (
        "Report each finding's code, bead id and blocking yes/no"
        in quality_rendered.stdout
    )
    assert steps["quality_wave_review"]["assignee"] == "quality-mgr"
    assert steps["quality_wave_review"]["labels"] == ["stage:qa", "phase-p9"]
    assert steps["hexide_wave_triage"]["assignee"] == "arch"
    assert steps["hexide_wave_triage"]["needs"] == [
        "hexide_wave_review_1",
        "quality_wave_review",
    ]
    edges = {(e["from"], e["to"], e["type"]) for e in graph["edges"]}
    assert (
        "phase-1.wave_end-hexide_wave_triage",
        "phase-1.wave_end-hexide_wave_review_1",
        "blocks",
    ) in edges
    assert (
        "phase-1.wave_end-hexide_wave_triage",
        "phase-1.wave_end-quality_wave_review",
        "blocks",
    ) in edges
    report = steps["hexide_wave_report"]
    assert report["assignee"] == "lead" and report["needs"] == ["hexide_wave_triage"]
    assert report["labels"] == ["stage:land", "phase-p9"]
    assert report["metadata"]["report_pr"] == [
        "wave-1/hexide_wave_review_1.json",
        "wave-1/quality_wave_review.json",
        "wave-1/architect.json",
        "hexide-wave-1-report.html",
    ]
    assert not any(
        e["to"] == "phase-1.wave_end-hexide_wave_report" for e in graph["edges"]
    ), "nothing outside wave N's own closure may wait on the report"


def test_reviewer_uses_verbatim_aggressive_method():
    text = (FORMULAS.parent / "agents/hexide-bd-reviewer-aggressive.md").read_text()
    assert "Hunt for excess in every crate in scope" in text
    assert "`VALIDATION.INPUT`: a missing input" in text


@pytest.mark.parametrize(
    ("name", "overrides", "message"),
    [
        ("hexide-wave", {"wave": "x"}, "invalid float literal"),
        ("hexide-wave", {"wave": "0"}, "invalid float literal"),
        ("hexide-wave-end", {"wave": "x"}, "invalid float literal"),
        (
            "hexide-wave-end",
            {"mode": "bogus"},
            "invalid float literal",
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


def test_explicit_scopes_are_isolated_and_all_feed_triage(repo):
    import importlib.util
    import subprocess
    import xml.etree.ElementTree as ET

    variables = {
        "mode": "aggressive",
        "wave": "2",
        "quality": "quality-mgr",
        "reduce": ["core", "store:cache", "store:ports"],
        "base_commit": "base",
        "frozen_commit": "frozen",
        "reviewer": "reviewer",
        "architect": "architect",
        "report_bead": "phase-findings",
    }
    graph, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    review_ids = [f"hexide_wave_review_{n}" for n in (1, 2, 3)]
    assert steps["hexide_wave_triage"]["needs"] == [*review_ids, "quality_wave_review"]
    edges = {
        (edge["from"], edge["to"])
        for edge in graph["edges"]
        if edge["type"] == "blocks"
    }
    for step_id in review_ids:
        assert (
            "phase-1.wave_end-hexide_wave_triage",
            f"phase-1.wave_end-{step_id}",
        ) in edges
    spec = importlib.util.spec_from_file_location(
        "scope_launcher", FORMULAS.parent / "review_impl.py"
    )
    launcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(launcher)
    for step_id, scope in zip(
        review_ids, ["crates/core", "crates/store/cache", "crates/store/ports"]
    ):
        metadata = steps[step_id]["metadata"]
        assert metadata["scope"] == metadata["reduce"] == [scope]
        assert metadata["frozen_commit"] == "frozen"
        context = {
            **variables,
            **metadata,
            "task_id": step_id,
            "worktree_path": "/source",
            "phase_lead": "lead",
            "hexide_root": "/hexide",
            "repository_name": "project",
        }
        var_file = repo[0] / f"{step_id}.json"
        var_file.write_text(json.dumps(context))
        assignment = repo[0] / f"{step_id}.xml"
        subprocess.run(
            [
                "sc-compose",
                "render",
                "--strict",
                "--file",
                str(FORMULAS.parent / "references/review-assignment.xml.j2"),
                "--var-file",
                str(var_file),
                "--output",
                str(assignment),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        task = ET.parse(assignment).getroot()
        assert "lines_reviewed_by_crate" in task.findtext(
            "steps/step[@id='review_scope']"
        )
        calls = []

        def capture(args, **kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, "{}", "")

        inputs = json.loads(task.findtext("inputs"))
        inputs["revision"] = (
            "frozen"  # the assigned reviewer pins and records the SHA at start
        )
        task.find("inputs").text = json.dumps(inputs)
        ET.ElementTree(task).write(assignment)
        launcher.launch(assignment, runner=capture)
        prompt = json.JSONDecoder().raw_decode(calls[0][-1].split("verbatim: ", 1)[1])[
            0
        ]
        assert f"revision=frozen, scope={scope}, consumers=[none]" in prompt
        if scope.startswith("crates/store/"):
            assert "scope=crates/store," not in prompt


@pytest.mark.parametrize("mode", ["aggressive", "normal", "conservative"])
@pytest.mark.parametrize("reduce", ["", [], ["core", "core:20"]])
def test_empty_and_nonaggressive_scopes_inherit_phase_without_skipping(
    repo, mode, reduce
):
    variables = {
        "mode": mode,
        "wave": "1",
        "quality": "quality-mgr",
        "reduce": reduce,
        "base_commit": "base",
        "frozen_commit": "frozen",
        "reviewer": "reviewer",
        "architect": "architect",
        "report_bead": "findings",
    }
    _, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    reviews = [
        step for key, step in steps.items() if key.startswith("hexide_wave_review_")
    ]
    assert len(reviews) == 1
    metadata = reviews[0]["metadata"]
    inherited = mode != "aggressive" or not reduce
    if inherited:
        assert "scope" not in metadata
        assert metadata["reduce"] == (
            [reduce] if isinstance(reduce, str) and reduce else list(reduce or [])
        )
    else:
        assert metadata["scope"] == metadata["reduce"] == ["crates/core"]
    assert steps["hexide_wave_triage"]["needs"] == [
        "hexide_wave_review_1",
        "quality_wave_review",
    ]


@pytest.mark.parametrize(
    "mode,reduce", [("normal", []), ("aggressive", ["core", "api"])]
)
def test_plan_time_reviews_and_qa_depend_on_every_dev(repo, mode, reduce):
    from atm_bd import relations

    variables = {
        "phase": "p9",
        "mode": mode,
        "wave": "1",
        "quality": "qa",
        "reduce": reduce,
        "base_commit": "base",
        "frozen_commit": "frozen",
        "reviewer": "reviewer",
        "architect": "architect",
        "report_bead": "findings",
    }
    _, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    dev_ids = ["dev-1", "dev-2"]
    targets = [
        "quality_wave_review",
        *[name for name in steps if name.startswith("hexide_wave_review_")],
    ]
    sidecar = repo[0] / "formulas/hexide-wave-end.relations.json"
    actual = [
        relation
        for target in targets
        for relation in relations(
            sidecar, {"dev_beads": dev_ids, "review_step": target}
        )
    ]
    expected = {
        ("step:" + target, "bead:" + dev, "blocks")
        for target in targets
        for dev in dev_ids
    }
    assert {(r["from"], r["to"], r["type"]) for r in actual} == expected
    graph, _ = preview(
        repo, "hexide-wave-end", variables, parent="phase-1", extra_relations=actual
    )
    edges = {(e["from"], e["to"], e["type"]) for e in graph["edges"]}
    assert {
        (f"phase-1.wave_end-{target}", dev, "blocks")
        for target in targets
        for dev in dev_ids
    } <= edges
    assert steps["hexide_wave_triage"]["needs"] == [*targets[1:], "quality_wave_review"]


def test_plan_time_wave_end_allows_unknown_frozen_commit(repo):
    variables = {
        "phase": "p9",
        "mode": "normal",
        "wave": "1",
        "quality": "qa",
        "reduce": [],
        "base_commit": "base",
        "reviewer": "reviewer",
        "architect": "architect",
        "report_bead": "findings",
    }
    _, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    assert all(
        step["metadata"]["frozen_commit"] == ""
        for name, step in steps.items()
        if name != "hexide_wave_report"
    )


def test_wave_formula_preserves_fix_stage(repo):
    variables = {
        "phase": "p9",
        "wave": "2",
        "branch": "wave/2",
        "worktree": "/work",
        "base_commit": "base",
        "work": [
            {
                "id": "fix",
                "title": "fix",
                "description": "fix",
                "assignee": "dev",
                "stage": "fix",
            },
            {"id": "dev", "title": "dev", "description": "dev", "assignee": "dev"},
        ],
    }
    _, steps = preview(repo, "hexide-wave", variables)
    assert steps["fix"]["metadata"]["template"] == "references/dev-assignment.xml.j2"
    assert steps["fix"]["labels"] == ["stage:fix", "phase-p9"]
    assert steps["dev"]["labels"] == ["stage:dev", "phase-p9"]


def test_phase_end_is_poured_at_plan_with_named_owners_and_order(repo):
    variables = {
        "phase": "p9",
        "phase_lead": "lead",
        "quality": "qa",
        "architect": "architect",
        "final_wave_beads": ["dev-1"],
        "waves": ["1", "2"],
    }
    graph, steps = preview(
        repo, "hexide-phase-end", variables, parent="phase-1", ref="phase_end"
    )
    owners = {
        "land_stack": "lead",
        "create_pr": "lead",
        "phase_review": "qa",
        "findings_audit": "qa",
        "architect_final_review": "architect",
        "fixes_re_review": "qa",
        "hexide_retrospective": "architect",
        "complete_pr": "lead",
        "stop_phase": "lead",
    }
    assert set(steps) == set(owners)
    assert {name: step["assignee"] for name, step in steps.items()} == owners
    assert all(
        step["metadata"]["phase"] == "p9" and "phase-p9" in step["labels"]
        for step in steps.values()
    )
    needs = {
        "create_pr": ["land_stack"],
        "phase_review": ["create_pr"],
        "findings_audit": ["create_pr"],
        "architect_final_review": ["create_pr"],
        "fixes_re_review": ["phase_review", "findings_audit", "architect_final_review"],
        "hexide_retrospective": [
            "phase_review",
            "findings_audit",
            "architect_final_review",
        ],
        "complete_pr": ["fixes_re_review", "hexide_retrospective"],
        "stop_phase": ["complete_pr"],
    }
    assert {name: step.get("needs", []) for name, step in steps.items()} == {
        name: needs.get(name, []) for name in owners
    }
    assert len([name for name in steps if name == "findings_audit"]) == 1
    assert steps["hexide_retrospective"]["metadata"]["report_files"] == [
        "wave-1/architect.json",
        "wave-2/architect.json",
    ]
    assert_compiles(steps)
    assert ("phase-1.phase_end-land_stack", "dev-1", "blocks") in {
        (e["from"], e["to"], e["type"]) for e in graph["edges"]
    }
    assert len([node for node in graph["nodes"] if node.get("step")]) == len(owners)
