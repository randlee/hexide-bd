"""Preview the wave formulas with the sc-compose CLI, without a beads DB."""

import json
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
from test_simple_cron_diagram import controlled_commands, cron, install_close_templates  # noqa: F401 - autouse fixture controls external commands

ROOT = Path(__file__).parents[1]


FORMULAS = Path(__file__).parents[1] / "bases/hexide-bd-base/formulas"


@pytest.fixture
def repo(tmp_path):
    from atm_bd import relations  # noqa: F401 - fails when the API is missing

    assert shutil.which("sc-compose"), "sc-compose 1.9.0 is required"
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

    with tempfile.TemporaryDirectory() as repo:
        install_close_templates(Path(repo))
        for name, step in steps.items():
            values = {**step["metadata"], "task_id": name}
            values |= cron.worktree_values(step, lambda branch: f"/worktrees/{branch}")
            with tempfile.NamedTemporaryFile("w", suffix=".json") as var_file:
                json.dump(values, var_file)
                var_file.flush()
                check = ["sc-compose", "validate", "--file"]
                check += [str(ROOT / values["template"]), "--var-file", var_file.name]
                result = subprocess.run(
                    check + ["--check-render", "--strict"],
                    check=False,
                    capture_output=True,
                    text=True,
                )
            assert result.returncode == 0, f"{name}: {result.stdout}{result.stderr}"


def preview(
    repo, name, variables, *, parent=None, extra_relations=None, ref="wave_end", omit=()
):
    from atm_bd import relations

    root, fake = repo
    variables = {
        "phase": "p9",
        "branch": "wave/phase-a-1",
        "phase_lead": "lead",
        "templates": str(ROOT / "references"),
        "scope": ["crates/core"],
        "hexide_root": "/hexide",
        "records_root": "/hexide/docs",
        "parent_branch": "integrate/phase-p9",
        "trunk": "integrate/phase-p9",
        "stack": 42,
        "dev_beads": ["dev-1", "dev-2"],
        **variables,
    }
    if name == "hexide-wave-end" and extra_relations is None:
        extra_relations = []
    for key in omit:
        variables.pop(key, None)
    stem = f"{parent}.{ref}.{name}" if parent else name
    rendered = root / f".atm-bd/pour/{stem}.formula.toml"
    rendered.parent.mkdir(parents=True, exist_ok=True)
    request = {
        "schema": "sc-compose/beads/v1",
        "operation": "preview_attach" if parent else "preview_pour",
        "working_directory": str(root),
        "rendered_formula": str(rendered),
        "template": f"formulas/{name}.formula.toml.j2",
        "formula_name": name,
        "compose_variables": variables,
        "bead_variables": {},
        "bd_executable": str(fake),
        "relations": extra_relations
        if extra_relations is not None
        else relations(root / f"formulas/{name}.relations.json", variables),
    }
    if parent:
        request.update(parent=parent, ref=ref)
    graph = compose(root, request)["graph"]
    steps = tomllib.loads(rendered.read_text())["steps"]
    return graph, {step["id"]: step for step in steps}


class Refusal(Exception):
    """An sc-compose refusal: its error code and message."""

    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code


def compose(root, request):
    """Run `sc-compose bead <operation>` on a v1 request; return its payload."""
    path = root / f"{request['formula_name']}.request.json"
    path.write_text(json.dumps(request))
    command = request["operation"].replace("_", "-")
    args = ["sc-compose", "bead", command, "--request", str(path), "--json"]
    done = subprocess.run(args, cwd=root, capture_output=True, text=True, check=False)
    payload = json.loads(done.stdout)["payload"]
    if done.returncode:
        failed = payload.get("error") or payload["outcome"]["failed"]
        raise Refusal(failed["code"], done.stdout)
    return payload


def test_wave_preview_requires_linked_pr_before_work(repo):
    variables = {
        "phase": "p9",
        "wave": "1",
        "branch": "wave/phase-a-1",
        "base_commit": "abc123",
        "work": [
            {
                "id": "one",
                "title": "First",
                "description": "First work",
                "dev": "dev1",
                "paths": "src/module.py",
                "commands": "pytest tests/module",
                "line_budget": 12,
            },
            {
                "id": "two",
                "title": "Second",
                "description": "Second work",
                "dev": "dev2",
                "paths": "src/module.py",
                "commands": "pytest tests/module",
                "line_budget": 12,
            },
        ],
    }
    graph, steps = preview(repo, "hexide-wave", variables)
    assert list(steps) == ["wave_pr", "one", "two"]
    assert {n["step"] for n in graph["nodes"] if n["step"]} == {"wave_pr", "one", "two"}
    first = steps["wave_pr"]
    assert first["assignee"] == "lead"
    assert first["labels"] == ["stage:land", "phase-p9"]
    assert first["metadata"] == {
        "phase": "p9",
        "wave": "1",
        "branch": "wave/phase-a-1",
        "parent_branch": "integrate/phase-p9",
        "base_commit": "abc123",
        "trunk": "integrate/phase-p9",
        "stack": 42,
        "template": "references/land-assignment.xml.j2",
    }
    assert (
        "/sc-gh-stack-view --stack 42 --trunk integrate/phase-p9"
        in first["description"]
    )
    assert "linked, COHERENT and mergeable" in first["description"]
    description = first["description"]
    assert "git commit --allow-empty" in description
    assert "wave 1 start" in description
    assert "git push -u origin wave/phase-a-1" in description
    assert description.index("git push -u origin wave/phase-a-1") < description.index(
        "Open the PR"
    )
    assert steps["one"]["assignee"] == "dev1"
    assert steps["one"]["labels"] == ["stage:dev", "phase-p9"]
    assert steps["one"]["metadata"]["template"] == "references/dev-assignment.xml.j2"
    assert_compiles(steps)
    assert {(e["from"], e["to"]) for e in graph["edges"] if e["type"] == "blocks"} == {
        ("step:one", "step:wave_pr"),
        ("step:two", "step:wave_pr"),
    }


@pytest.mark.parametrize(
    "field", ["branch", "base_commit", "parent_branch", "trunk", "stack"]
)
def test_wave_pr_stack_information_is_required(repo, field):
    with pytest.raises(Refusal) as error:
        preview(
            repo,
            "hexide-wave",
            {"wave": "1", "base_commit": "base", "work": []},
            omit=[field],
        )
    assert error.value.code == "BEADS_RENDER_FAILED"
    assert field in str(error.value)


@pytest.mark.parametrize("stage", ["dev", "fix", "clear"])
@pytest.mark.parametrize(
    "budget_fields",
    [
        {},
        {"line_budget": None},
        {"line_budget": "12"},
        {"line_budget": True},
        {"line_budget": 1.5},
    ],
)
def test_missing_line_budget_refuses_before_pour(repo, stage, budget_fields):
    name = "hexide-hotfix" if stage == "clear" else "hexide-wave"
    item = {
        "id": "budget_check",
        "title": "Budget",
        "description": "Budget",
        "dev": "dev",
        "paths": "src/module.py",
        "commands": "pytest tests/module",
    }
    item.update({"path": "clear"} if stage == "clear" else {"stage": stage})
    item.update(budget_fields)
    variables = {"wave": "1", "base_commit": "base", "architect": "arch", "qa": "qa"}
    variables["issues" if stage == "clear" else "work"] = [item]
    with pytest.raises(Refusal) as error:
        preview(repo, name, variables, extra_relations=[])
    assert error.value.code == "BEADS_RENDER_FAILED"
    assert "budget_check" in str(error.value)
    assert "line_budget" in str(error.value)


@pytest.mark.parametrize("stage", ["dev", "fix", "clear"])
@pytest.mark.parametrize("budget", [-12, 0, 12])
def test_line_budget_is_numeric_metadata(repo, stage, budget):
    name = "hexide-hotfix" if stage == "clear" else "hexide-wave"
    item = {
        "id": "budget_check",
        "title": "Budget",
        "description": "Budget",
        "dev": "dev",
        "paths": "src/module.py",
        "commands": "pytest tests/module",
        "line_budget": budget,
    }
    item.update({"path": "clear"} if stage == "clear" else {"stage": stage})
    variables = {"wave": "1", "base_commit": "base", "architect": "arch", "qa": "qa"}
    variables["issues" if stage == "clear" else "work"] = [item]
    _, steps = preview(repo, name, variables, extra_relations=[])
    actual = steps["budget_check"]["metadata"]["line_budget"]
    assert type(actual) is int
    assert actual == budget


@pytest.mark.parametrize("stage", ["clear", "dev", "fix"])
@pytest.mark.parametrize("field", ["paths", "commands"])
@pytest.mark.parametrize("value", [None, "", "missing"])
def test_missing_work_scope_refuses_before_pour(repo, stage, field, value):
    name = "hexide-hotfix" if stage == "clear" else "hexide-wave"
    item = {
        "id": "scope_check",
        "title": "Scope",
        "description": "Scope",
        "dev": "dev",
        "line_budget": 0,
        "paths": "src/module.py",
        "commands": "pytest tests/module",
    }
    item.update({"path": "clear"} if stage == "clear" else {"stage": stage})
    if value == "missing":
        item.pop(field)
    else:
        item[field] = value
    variables = {"wave": "1", "base_commit": "base", "architect": "arch", "qa": "qa"}
    variables["issues" if stage == "clear" else "work"] = [item]
    with pytest.raises(Refusal) as error:
        preview(repo, name, variables, extra_relations=[])
    assert error.value.code == "BEADS_RENDER_FAILED"
    assert "scope_check" in str(error.value)
    assert "paths and commands" in str(error.value)


@pytest.mark.parametrize("stage", ["clear", "dev", "fix"])
def test_work_scope_is_preserved_in_metadata(repo, stage):
    name = "hexide-hotfix" if stage == "clear" else "hexide-wave"
    item = {
        "id": "scope_check",
        "title": "Scope",
        "description": "Scope",
        "dev": "dev",
        "line_budget": 0,
        "paths": "src/module.py",
        "commands": "pytest tests/module",
    }
    item.update({"path": "clear"} if stage == "clear" else {"stage": stage})
    variables = {"wave": "1", "base_commit": "base", "architect": "arch", "qa": "qa"}
    variables["issues" if stage == "clear" else "work"] = [item]
    _, steps = preview(repo, name, variables, extra_relations=[])
    assert steps["scope_check"]["metadata"]["paths"] == item["paths"]
    assert steps["scope_check"]["metadata"]["commands"] == item["commands"]


def test_wave_preview_preserves_explicit_work_dependencies(repo):
    variables = {
        "phase": "p9",
        "wave": "1",
        "branch": "wave/phase-a-1",
        "base_commit": "abc123",
        "work": [
            {
                "id": "contract",
                "title": "Contract",
                "description": "Contract",
                "dev": "dev1",
                "paths": "src/module.py",
                "commands": "pytest tests/module",
                "line_budget": 12,
            },
            {
                "id": "consumer",
                "title": "Consumer",
                "description": "Consumer",
                "dev": "dev2",
                "paths": "src/module.py",
                "commands": "pytest tests/module",
                "line_budget": 12,
                "needs": ["contract"],
            },
        ],
    }
    graph, steps = preview(repo, "hexide-wave", variables)
    assert steps["contract"]["needs"] == ["wave_pr"]
    assert steps["consumer"]["needs"] == ["wave_pr", "contract"]
    assert ("step:consumer", "step:contract", "blocks") in {
        (edge["from"], edge["to"], edge["type"]) for edge in graph["edges"]
    }


@pytest.mark.parametrize("target", ["plugins/hexide-bd", "hexide-bd"])
def test_aggressive_reduce_scope_preserves_repository_relative_path(repo, target):
    variables = {
        "mode": "aggressive",
        "wave": "1",
        "qa": "quality-mgr",
        "reduce": [target],
        "base_commit": "base",
        "frozen_commit": "frozen",
        "architect": "architect",
        "report_bead": "findings",
    }
    _, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    metadata = steps["hexide_wave_review_1"]["metadata"]
    assert metadata["scope"] == metadata["reduce"] == [target]


def test_wave_end_preview_contains_every_mandatory_review(repo):
    variables = {
        "mode": "aggressive",
        "wave": "1",
        "qa": "quality-mgr",
        "reduce": "crates/core:20",
        "base_commit": "abc123",
        "frozen_commit": "def456",
        "architect": "arch",
        "report_bead": "findings",
    }
    graph, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    assert {n["step"] for n in graph["nodes"] if n["step"]} == {
        "quality_wave_review",
        "hexide_wave_gates",
        "hexide_wave_review_1",
        "hexide_wave_triage",
        "hexide_wave_report",
    }
    assert steps["hexide_wave_review_1"]["title"] == "hexide-wave-review crates/core"
    assert steps["hexide_wave_review_1"]["assignee"] == "lead"
    assert steps["hexide_wave_review_1"]["labels"] == ["stage:review", "phase-p9"]
    common = {
        "phase": "p9",
        "branch": "wave/phase-a-1",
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
        "templates": str(ROOT / "references"),
    }
    variables_file = repo[0] / "triage-vars.json"
    variables_file.write_text(json.dumps(context))
    rendered = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(ROOT / "references/architect-triage-assignment.xml.j2"),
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
            str(ROOT / "references/quality-wave-review-assignment.xml.j2"),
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
        "hexide_wave_gates",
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
    text = (ROOT / "agents/hexide-bd-reviewer-aggressive.md").read_text()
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
    variables = {
        "phase": "p9",
        "wave": "1",
        "branch": "b",
        "base_commit": "base",
        "work": [],
        "mode": "normal",
        "qa": "qa",
        "reduce": "",
        "frozen_commit": "frozen",
        "architect": "architect",
        "report_bead": "findings",
        **overrides,
    }
    with pytest.raises(Refusal) as error:
        preview(
            repo, name, variables, parent="phase-1" if name.endswith("end") else None
        )
    assert error.value.code == "BEADS_RENDER_FAILED"
    assert message in str(error.value)


def test_changed_wave_repour_request_renders_revised_work(repo):
    """The repour request a lead sends for a changed wave renders and validates."""
    root, fake = repo
    revised_work = [
        {
            "id": "one",
            "title": "Revised",
            "description": "Updated",
            "dev": "dev1",
            "paths": "src/module.py",
            "commands": "pytest tests/module",
            "line_budget": 12,
        },
        {
            "id": "two",
            "title": "Added",
            "description": "New",
            "dev": "dev2",
            "paths": "src/module.py",
            "commands": "pytest tests/module",
            "line_budget": 12,
        },
    ]
    rendered = root / ".atm-bd/pour/hexide-wave.formula.toml"
    rendered.parent.mkdir(parents=True)
    variables = {
        "phase": "p9",
        "wave": "1",
        "branch": "wave/phase-a-1",
        "phase_lead": "lead",
    }
    variables.update(
        base_commit="abc123",
        parent_branch="integrate/phase-p9",
        trunk="integrate/phase-p9",
        stack=42,
        work=revised_work,
    )
    payload = compose(
        root,
        {
            "schema": "sc-compose/beads/v1",
            "operation": "validate",
            "working_directory": str(root),
            "rendered_formula": str(rendered),
            "template": "formulas/hexide-wave.formula.toml.j2",
            "formula_name": "hexide-wave",
            "compose_variables": variables,
            "bead_variables": {},
            "bd_executable": str(fake),
            "relations": [],
        },
    )
    assert payload["outcome"] == "succeeded"
    steps = {step["id"]: step for step in tomllib.loads(rendered.read_text())["steps"]}
    assert {steps["one"]["title"], steps["two"]["title"]} == {"Revised", "Added"}
    assert steps["two"]["assignee"] == "dev2"


def test_explicit_scopes_are_isolated_and_all_feed_triage(repo):
    import subprocess
    import xml.etree.ElementTree as ET

    variables = {
        "mode": "aggressive",
        "wave": "2",
        "qa": "quality-mgr",
        "reduce": ["crates/core", "crates/store:cache", "crates/store:ports"],
        "base_commit": "base",
        "frozen_commit": "frozen",
        "architect": "architect",
        "report_bead": "phase-findings",
    }
    graph, steps = preview(repo, "hexide-wave-end", variables, parent="phase-1")
    review_ids = [f"hexide_wave_review_{n}" for n in (1, 2, 3)]
    assert steps["hexide_wave_triage"]["needs"] == [*review_ids, "quality_wave_review", "hexide_wave_gates"]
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
    from hexide_test_support import load

    launcher = load("review_impl")
    for step_id, scope in zip(
        review_ids, ["crates/core", "crates/store/cache", "crates/store/ports"]
    ):
        metadata = steps[step_id]["metadata"]
        assert metadata["scope"] == metadata["reduce"] == [scope]
        assert "repository_name" not in metadata
        assert metadata["hexide_root"] == "/hexide"
        assert metadata["records_root"] == "/hexide/docs"
        assert metadata["frozen_commit"] == "frozen"
        context = {
            **variables,
            **metadata,
            "task_id": step_id,
            "worktree_path": "/source",
            "phase_lead": "lead",
            "hexide_root": "/hexide",
            "templates": str(ROOT / "references"),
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
                str(ROOT / "references/review-assignment.xml.j2"),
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

        def capture(args, calls=calls, **kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, "{}", "")

        inputs = json.loads(task.findtext("inputs"))
        inputs["revision"] = (
            "frozen"  # the assigned reviewer pins and records the SHA at start
        )
        task.find("inputs").text = json.dumps(inputs)
        ET.ElementTree(task).write(assignment)
        launcher.launch(
            assignment, runner=capture, lookup={"wave/phase-a-1": "/source"}.__getitem__
        )
        prompt = calls[0][-1]
        assert json.loads(prompt) == {
            **inputs,
            "worktree_path": "/source",
            "repo_root": "/source",
            "output_path": "/source/.atm-bd/reviews/" + step_id + ".json",
        }
        assert json.loads(prompt)["scope"] == [scope]
        assert "repository_name" not in inputs and "consumer_name" not in inputs


@pytest.mark.parametrize("mode", ["aggressive", "normal", "conservative"])
@pytest.mark.parametrize("reduce", ["", [], ["crates/core", "crates/core:20"]])
def test_empty_and_nonaggressive_scopes_inherit_phase_without_skipping(
    repo, mode, reduce
):
    variables = {
        "mode": mode,
        "wave": "1",
        "qa": "quality-mgr",
        "reduce": reduce,
        "base_commit": "base",
        "frozen_commit": "frozen",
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
        assert metadata["scope"] == ["crates/core"]
        assert metadata["reduce"] == (
            [reduce] if isinstance(reduce, str) and reduce else list(reduce or [])
        )
    else:
        assert metadata["scope"] == metadata["reduce"] == ["crates/core"]
    assert steps["hexide_wave_triage"]["needs"] == [
        "hexide_wave_review_1",
        "quality_wave_review",
        "hexide_wave_gates",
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
        "qa": "qa",
        "reduce": reduce,
        "base_commit": "base",
        "frozen_commit": "frozen",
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
    assert steps["hexide_wave_triage"]["needs"] == [*targets[1:], "quality_wave_review", "hexide_wave_gates"]


def test_plan_time_wave_end_allows_unknown_frozen_commit(repo):
    variables = {
        "phase": "p9",
        "mode": "normal",
        "wave": "1",
        "qa": "qa",
        "reduce": [],
        "base_commit": "base",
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
        "branch": "wave/phase-a-2",
        "base_commit": "base",
        "work": [
            {
                "id": "fix",
                "title": "fix",
                "description": "fix",
                "dev": "dev",
                "paths": "src/module.py",
                "commands": "pytest tests/module",
                "line_budget": 12,
                "stage": "fix",
            },
            {
                "id": "dev",
                "title": "dev",
                "description": "dev",
                "dev": "dev",
                "paths": "src/module.py",
                "commands": "pytest tests/module",
                "line_budget": 12,
            },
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
        "qa": "qa",
        "architect": "architect",
        "final_wave_beads": ["dev-1"],
        "waves": ["1", "2"],
        "integration_branch": "integrate/phase-p9",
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
    assert steps["hexide_retrospective"]["metadata"]["action"] == "phase_report"
    assert steps["hexide_retrospective"]["metadata"]["report_files"] == [
        "wave-1/architect.json",
        "wave-2/architect.json",
    ]
    assert_compiles(steps)
    assert ("phase-1.phase_end-land_stack", "dev-1", "blocks") in {
        (e["from"], e["to"], e["type"]) for e in graph["edges"]
    }
    assert len([node for node in graph["nodes"] if node.get("step")]) == len(owners)


@pytest.mark.parametrize(
    "missing", ["scope", "hexide_root", "records_root", "dev_beads"]
)
def test_wave_end_requires_review_inputs(repo, missing):
    root, _ = repo
    variables = {
        "phase": "p",
        "wave": "1",
        "branch": "wave/phase-a-1",
        "mode": "normal",
        "qa": "qa",
        "reduce": [],
        "base_commit": "abc",
        "architect": "arch",
        "phase_lead": "lead",
        "report_bead": "report",
        "scope": ["src"],
        "hexide_root": "/hexide",
        "records_root": "/hexide/docs",
        "dev_beads": ["dev-1"],
    }
    del variables[missing]
    path = root / "vars.json"
    path.write_text(json.dumps(variables))
    result = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(root / "formulas/hexide-wave-end.formula.toml.j2"),
            "--var-file",
            str(path),
            "--output",
            str(root / "render.toml"),
        ],
        check=False,
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert missing in result.stderr


def test_wave_end_refuses_empty_dev_beads(repo):
    with pytest.raises(Refusal) as error:
        preview(
            repo,
            "hexide-wave-end",
            {
                "wave": "1",
                "mode": "normal",
                "qa": "qa",
                "reduce": [],
                "base_commit": "base",
                "architect": "arch",
                "report_bead": "findings",
                "dev_beads": [],
            },
        )
    assert error.value.code == "BEADS_RENDER_FAILED"
    assert "dev_beads" in str(error.value)


def test_phase_end_refuses_empty_final_wave_beads(repo):
    with pytest.raises(Refusal) as error:
        preview(
            repo,
            "hexide-phase-end",
            {
                "waves": ["1"],
                "phase_lead": "lead",
                "qa": "qa",
                "architect": "arch",
                "integration_branch": "phase-h",
                "final_wave_beads": [],
            },
            parent="phase-1",
            ref="phase_end",
        )
    assert error.value.code == "BEADS_RENDER_FAILED"
    assert "final_wave_beads" in str(error.value)


def test_review_and_land_assignments_guard_the_poured_blockers(repo):
    variables = {
        "wave": "1",
        "mode": "normal",
        "qa": "qa",
        "reduce": [],
        "base_commit": "base",
        "architect": "arch",
        "report_bead": "findings",
    }
    _, reviews = preview(repo, "hexide-wave-end", variables)

    def render(name, metadata):
        values = {
            "templates": str(ROOT / "references"),
            "task_id": name,
            "worktree_path": "/wave",
            **metadata,
        }
        path = repo[0] / "assignment-vars.json"
        path.write_text(json.dumps(values))
        return subprocess.run(
            [
                "sc-compose",
                "render",
                "--strict",
                "--file",
                str(ROOT / metadata["template"]),
                "--var-file",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout

    for name in ("hexide_wave_review_1", "quality_wave_review", "hexide_wave_triage"):
        metadata = reviews[name]["metadata"]
        assert metadata["dev_beads"] == ["dev-1", "dev-2"]
        text = render(name, metadata)
        assert "If any id in metadata.dev_beads is not closed" in text
        assert "bd dep add <this> <id> --type blocks" in text
        assert "tell the phase lead, and stop" in text

    _, phase = preview(
        repo,
        "hexide-phase-end",
        {
            "waves": ["1"],
            "phase_lead": "lead",
            "qa": "qa",
            "architect": "arch",
            "integration_branch": "phase-h",
            "final_wave_beads": ["dev-1"],
        },
        parent="phase-1",
        ref="phase_end",
    )
    for name in ("land_stack", "create_pr", "complete_pr", "stop_phase"):
        metadata = phase[name]["metadata"]
        text = render(name, metadata)
        if name == "land_stack":
            assert metadata["final_wave_beads"] == ["dev-1"]
            assert "If any id in metadata.final_wave_beads is not closed" in text
            assert "bd dep add <this> <id> --type blocks" in text
        else:
            assert "final_wave_beads" not in metadata
            assert "pour lost its edges" not in text


def test_two_attached_waves_export_plan_index(repo):
    import runpy

    from atm_bd.plan_graph import build_graph, export_graph, read_index

    root, fake = repo
    phase_root = "hxd-phase-e"
    wave_ids = [f"{phase_root}.waves-wave_{n}" for n in (1, 2)]
    work_ids = [f"{wave}.wave-work" for wave in wave_ids]
    existing = root / "existing.json"
    existing.write_text(json.dumps([phase_root]))
    fake.write_text(
        fake.read_text().replace(
            'ident in ("phase-1", "dev-1", "dev-2", "work")',
            'ident in json.loads(pathlib.Path("existing.json").read_text())',
        )
    )
    containers, steps = preview(
        repo,
        "hexide-waves",
        {"phase": "e", "waves": ["1", "2"]},
        parent=phase_root,
        ref="waves",
    )
    beads = [{"id": phase_root}]

    def snapshot(graph, definitions):
        rows = []
        for node in graph["nodes"]:
            if node["step"] is None:
                continue
            row = {**definitions[node["step"]], "id": node["id"], "dependencies": []}
            for edge in graph["edges"]:
                if edge["from"] != row["id"]:
                    continue
                if edge["type"] == "parent-child":
                    row["parent"] = edge["to"]
                else:
                    row["dependencies"].append({"id": edge["to"], "type": edge["type"]})
            rows.append(row)
        return rows

    beads.extend(snapshot(containers, steps))
    existing.write_text(json.dumps([row["id"] for row in beads]))
    for number, parent in enumerate(wave_ids, 1):
        graph, work = preview(
            repo,
            "hexide-wave",
            {
                "phase": "e",
                "wave": str(number),
                "base_commit": "abc123",
                "work": [
                    {
                        "id": "work",
                        "title": "Work",
                        "description": "Work",
                        "dev": "dev",
                        "paths": "src/module.py",
                        "commands": "pytest tests/module",
                        "line_budget": 0,
                    }
                ],
            },
            parent=parent,
            ref="wave",
            extra_relations=[]
            if number == 1
            else [
                {"from": "step:work", "to": f"bead:{work_ids[0]}", "type": "blocks"},
            ],
        )
        beads.extend(snapshot(graph, work))
        existing.write_text(json.dumps([row["id"] for row in beads]))
    profile = runpy.run_path(str(ROOT / "__init__.py"))["PhaseProfile"]()
    graph = build_graph(phase_root, profile.container_stage, beads)
    names = [f"phase-e.waves-wave_{n}" for n in (1, 2)]
    assert graph["index"] == [
        {"sprint": names[0], "depends_on": []},
        {"sprint": names[1], "depends_on": [names[0]]},
    ]
    assert all(f"hxd-{name}" == ident for name, ident in graph["containers"].items())
    index, dag = export_graph(root, "e", "plans/phase-e/phase-e.jsonl", graph)
    assert read_index(root, str(index.relative_to(root))) == (graph["index"], [])
    assert dag.is_file()
