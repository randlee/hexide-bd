"""Check the reviewer startup version stays in sync with its metadata."""

from pathlib import Path


def test_review_methods_preserve_their_sources():
    import hashlib

    root = Path(__file__).parents[1]
    normal = (
        (root / "agents/hexide-bd-reviewer.md")
        .read_bytes()
        .replace(
            b"- `output_path` (optional): when given, write review JSON there; your one permitted write.\n",
            b"",
            1,
        )
        .replace(
            b"- No worktree edits except `output_path` when given; no git writes.",
            b"- No worktree edits or git writes.",
            1,
        )
    )
    assert (
        hashlib.sha256(
            normal.replace(b"<hexide_root>/docs/adrs/", b"docs/adrs/")
        ).hexdigest()
        == "8950d70cdea0369be5178b1bd6be8e1238cb3ed9168e0b2508c3dd89edd1ee22"
    )
    aggressive = (root / "agents/hexide-bd-reviewer-aggressive.md").read_text()
    original = (
        aggressive.replace(
            "- `repo_root`, `hexide_root`: required paths; read Hexide's README defaults.",
            "- `repo_root` (string, required): absolute path of the repository checkout.",
            1,
        )
        .replace(
            "- `revision`, `output_path`: required pinned commit and JSON destination.",
            "- `revision` (string, required): the commit to review; read code at this revision only.",
            1,
        )
        .replace(
            "- Read-only except writing `output_path`; create no issues or other files.",
            "- Read-only. Never edit files, create issues or render reports.",
            1,
        )
        .replace("name: hexide-bd-reviewer-aggressive\n", "name: hexide-review\n", 1)
        .replace(
            "restricting code growth: `.atm-bd/hexide-bd-base/resources/hexide-sprint-plan-guidelines.md`",
            "[restricting code growth](../../../docs/guidelines/code-growth.md)",
            1,
        )
    )
    assert (
        hashlib.sha256(original.encode()).hexdigest()
        == "ca2588edaf5f9d6c0d0d12d045e110f228e7c20ba86c3cc3b0a51df66d5873ed"
    )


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
            '"reviewer":"hexide-bd-reviewer"',
            '"finding_ref":"<finding id>"',
            "bd list -l phase-<x> -l stage:finding",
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
        "templates": str(Path(__file__).parents[1] / "references"),
        "phase": "p",
        "task_id": "review-1",
        "worktree_path": "/wave",
        "base_commit": "base",
        "frozen_commit": "pinned",
        "branch": "wave/1",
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
    assert task.find("launcher").get("model") is None
    assert inputs["revision"] == "origin/wave/1" and inputs["base_commit"] == "base"
    assert "layer_record" not in inputs
    assert inputs["scope"] == ["crates/core"] and inputs["consumers"] == ["/consumer"]
    assert inputs["budgets"] is None and inputs["builds_allowed"] is False
    assert task.findtext("output-path") == (
        output_path or "/wave/.atm-bd/reviews/review-1.json"
    )
    lifecycle = (
        task.findtext('steps/step[@id="a"]')
        + task.findtext('steps/step[@id="b"]')
        + task.findtext('steps/step[@id="c"]')
    )
    assert all(
        item in lifecycle
        for item in (
            "--claim",
            "atm task start",
            "scripts/review.py",
            "bd close",
            "atm task close",
            f"--template {values['templates']}/report-close.md.j2",
        )
    )


def load_launcher():
    import functools

    from hexide_test_support import load

    launcher = load("review_impl")
    worktrees = {"wave/1": "/source"}
    launcher.launch = functools.partial(launcher.launch, lookup=worktrees.__getitem__)
    return launcher


def rendered_assignment(tmp_path, **updates):
    import json
    import xml.etree.ElementTree as ET

    inputs = {
        "hexide_root": "/hexide",
        "branch": "wave/1",
        "revision": "pinned",
        "scope": ["crates/core"],
        "consumers": ["/consumer"],
        "mode": "aggressive",
        "repository_name": "sc-runtime",
        "consumer_name": "sc-agent",
        "reduce": ["crates/core"],
        "records_root": "/records",
    }
    inputs.update(updates)
    task = ET.Element("atm-task")
    ET.SubElement(task, "launcher")
    ET.SubElement(task, "inputs").text = json.dumps(inputs)
    ET.SubElement(task, "output-path").text = "/reports/core.json"
    assignment = tmp_path / "assignment.xml"
    ET.ElementTree(task).write(assignment)
    return assignment


@pytest.mark.parametrize("mode", ["aggressive", "normal", "conservative"])
def test_launcher_routes_mode_and_enforces_sonnet(tmp_path, mode):
    import json
    import subprocess
    import xml.etree.ElementTree as ET

    launcher = load_launcher()
    calls = []

    def runner(args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args, 0, "{}", "")

    path = rendered_assignment(tmp_path, mode=mode)
    assert launcher.launch(path, runner=runner) == "{}"
    args, kwargs = calls[0]
    assert args[args.index("--model") + 1] == "sonnet"
    agent = json.loads(args[args.index("--agents") + 1])["hexide-review"]
    assert agent["model"] == "sonnet"
    assert agent["tools"] == args[args.index("--tools") + 1].split(",")
    assert agent["tools"] == args[args.index("--allowedTools") + 1].split(",")
    assert args[args.index("--agent") + 1] == "hexide-review"
    assert "Agent" not in args[args.index("--tools") + 1].split(",")
    user_prompt = args[-1]
    payload = json.loads(user_prompt)
    assert payload["repo_root"] == payload["worktree_path"] == "/source"
    assert payload["output_path"] == "/reports/core.json"
    if mode == "aggressive":
        assert payload["scope"] == ["crates/core"]
    else:
        assert "layer_record" not in payload
        assert json.loads(user_prompt)["records_root"] == "/records"
        assert json.loads(user_prompt)["scope"] == {
            "kind": "slice",
            "modules": ["crates/core"],
        }
    filename = (
        "hexide-bd-reviewer-aggressive.md"
        if mode == "aggressive"
        else "hexide-bd-reviewer.md"
    )
    assert agent["prompt"] == (launcher.ROOT / "agents" / filename).read_text()
    assert kwargs["cwd"] == "/source" and kwargs["timeout"] == 1800


@pytest.mark.parametrize("case", ["xml", "json", "mode", "mode-invalid", "output-path"])
def test_bad_review_input_is_a_typed_refusal(tmp_path, case):
    import json
    import xml.etree.ElementTree as ET
    from atm_bd_types import ErrorId

    launcher = load_launcher()
    path = rendered_assignment(tmp_path)
    if case == "xml":
        path.write_text("<atm-task")
    else:
        task = ET.parse(path)
        if case == "json":
            task.find("inputs").text = "{"
        elif case.startswith("mode"):
            inputs = json.loads(task.findtext("inputs"))
            inputs.pop("mode")
            if case == "mode-invalid":
                inputs["mode"] = "invalid"
            task.find("inputs").text = json.dumps(inputs)
        else:
            task.getroot().remove(task.find("output-path"))
        task.write(path)

    def forbidden(*args, **kwargs):
        pytest.fail("invalid review input reached lookup or launch")

    with pytest.raises(launcher.ReviewFailure) as failure:
        launcher.launch(path, runner=forbidden, lookup=forbidden)
    assert failure.value.refusal.id == ErrorId.PHASE_CONFIG_INVALID


@pytest.mark.parametrize("key", ["scope", "hexide_root"])
def test_empty_review_inputs_refused_before_launch(tmp_path, key):
    from atm_bd_types import ErrorId

    launcher = load_launcher()
    with pytest.raises(launcher.ReviewFailure) as failure:
        launcher.launch(
            rendered_assignment(tmp_path, **{key: [] if key != "hexide_root" else ""}),
            runner=lambda *a, **k: pytest.fail("empty inputs launched"),
        )
    assert failure.value.refusal.id == ErrorId.PHASE_CONFIG_INVALID
    assert f"review missing {key}; supply review inputs" in str(failure.value)


def test_timeout_is_a_typed_refusal_without_waiting(tmp_path):
    import subprocess
    from atm_bd_types import ErrorId

    launcher = load_launcher()

    def timeout(args, **kwargs):
        raise subprocess.TimeoutExpired(args, kwargs["timeout"])

    with pytest.raises(launcher.ReviewFailure) as failure:
        launcher.launch(rendered_assignment(tmp_path), runner=timeout)
    assert failure.value.refusal.id == ErrorId.ATM_UNAVAILABLE
    assert "Claude review exceeded 1800s" in str(failure.value)


def test_assignment_launcher_uses_recorded_interpreter_from_plain_python(tmp_path):
    import json
    import os
    import shutil
    import subprocess
    import sys

    root = Path(__file__).parents[1]
    from conftest import fake_selector

    fake_selector(tmp_path, sys.executable)
    binary = tmp_path / "bin"
    binary.mkdir()
    capture = tmp_path / "called.json"
    fake = binary / "claude"
    fake.write_text(
        "#!/usr/bin/env python3\nimport json,os,sys\nfrom pathlib import Path\nPath(os.environ['REVIEW_CAPTURE']).write_text(json.dumps(sys.argv[1:]))\nprint('{}')\n"
    )
    fake.chmod(0o755)
    subprocess.run(["git", "init", "-q", "-b", "wave/1", str(tmp_path)], check=True)
    args = [
        shutil.which("python3"),
        str(root / "skills/hexide-bd/scripts/review.py"),
        str(rendered_assignment(tmp_path)),
    ]
    env = {
        **os.environ,
        "PATH": str(binary) + os.pathsep + os.environ["PATH"],
        "PYTHONNOUSERSITE": "1",
        "REVIEW_CAPTURE": str(capture),
    }
    # As installed: the recorded interpreter imports the hexide_bd package (hxd-r0v6).
    site = tmp_path / "site"
    site.mkdir()
    (site / "hexide_bd").symlink_to(root, target_is_directory=True)
    env["PYTHONPATH"] = str(site)
    result = subprocess.run(args, cwd=tmp_path, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    command = json.loads(capture.read_text())
    assert command[command.index("--model") + 1] == "sonnet"


@pytest.mark.parametrize("consumers", [[], None])
def test_launcher_preserves_consumers_and_explicit_scope(tmp_path, consumers):
    import json
    import subprocess

    launcher = load_launcher()
    seen = []

    def runner(args, **kwargs):
        seen.append(args[-1])
        return subprocess.CompletedProcess(args, 0, "{}", "")

    launcher.launch(
        rendered_assignment(
            tmp_path, consumers=consumers, consumer_name="", reduce=["extra:20"]
        ),
        runner=runner,
    )
    request = seen[0]
    payload = json.loads(request)
    assert payload["consumers"] == consumers
    assert payload["scope"] == ["crates/core"]
    assert payload["reduce"] == ["extra:20"]
    assert payload["repo_root"] == "/source"


@pytest.mark.parametrize("key", ["records_root"])
@pytest.mark.parametrize("mode", ["normal", "conservative"])
def test_normal_missing_records_refused_before_launch(tmp_path, key, mode):
    launcher = load_launcher()
    with pytest.raises(launcher.ReviewFailure) as failure:
        launcher.launch(
            rendered_assignment(tmp_path, mode=mode, **{key: ""}),
            runner=lambda *a, **k: pytest.fail("blank records launched"),
        )
    assert failure.value.refusal.id == launcher.ErrorId.PHASE_CONFIG_INVALID
    assert f"review missing {key}; supply {key} and retry the review" in str(
        failure.value
    )


def test_branch_resolves_to_its_worktree_or_holds(tmp_path):
    import subprocess

    listing = (
        "worktree /main\nHEAD aaa\nbranch refs/heads/develop\n\n"
        "worktree /wave\nHEAD bbb\nbranch refs/heads/wave/1\n\n"
        "worktree /detached\nHEAD ccc\ndetached\n"
    )
    calls = []

    def git(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, listing, "")

    launcher = load_launcher()
    assert launcher.worktree_for("wave/1", repo="/r", runner=git) == "/wave"
    assert calls[0] == ["git", "-C", "/r", "worktree", "list", "--porcelain"]
    with pytest.raises(launcher.NoWorktree) as held:
        launcher.worktree_for("wave/2", runner=git)
    assert str(held.value) == (
        "no worktree for branch wave/2; create it with the sc-git-worktree skill"
    )
    with pytest.raises(launcher.ReviewFailure, match="no worktree for branch wave/2"):
        launcher.launch(
            rendered_assignment(tmp_path, branch="wave/2"),
            lookup=lambda b: launcher.worktree_for(b, runner=git),
            runner=lambda *a, **k: pytest.fail("held review launched"),
        )


@pytest.mark.parametrize("key", ["repository_name", "consumer_name", "reduce"])
def test_launcher_does_not_require_deleted_prompt_inputs(tmp_path, key):
    import json
    import subprocess
    import xml.etree.ElementTree as ET

    launcher = load_launcher()
    path = rendered_assignment(tmp_path)
    task = ET.parse(path)
    inputs = json.loads(task.findtext("inputs"))
    inputs.pop(key)
    task.find("inputs").text = json.dumps(inputs)
    task.write(path)
    seen = []

    def runner(args, **kwargs):
        seen.append(json.loads(args[-1]))
        return subprocess.CompletedProcess(args, 0, "{}", "")

    assert launcher.launch(path, runner=runner) == "{}"
    assert key not in seen[0]


@pytest.mark.parametrize("deadline,timeout", [(None, 8), (103.0, 3.0)])
def test_worktree_lookup_uses_default_or_remaining_timeout(
    monkeypatch, deadline, timeout
):
    import subprocess
    from hexide_test_support import load

    worktrees = load("hexide_worktree")
    monkeypatch.setattr(worktrees.time, "monotonic", lambda: 100.0)
    observed = []

    def runner(args, **kwargs):
        observed.append(kwargs["timeout"])
        return subprocess.CompletedProcess(
            args, 0, "worktree /wave\nbranch refs/heads/wave/1\n", ""
        )

    assert worktrees.worktree_for("wave/1", runner=runner, deadline=deadline) == "/wave"
    assert observed == [timeout]


def test_expired_worktree_deadline_does_not_start_git(monkeypatch):
    import subprocess
    from hexide_test_support import load

    worktrees = load("hexide_worktree")
    monkeypatch.setattr(worktrees.time, "monotonic", lambda: 100.0)
    with pytest.raises(subprocess.TimeoutExpired):
        worktrees.worktree_for(
            "wave/1",
            deadline=100.0,
            runner=lambda *a, **k: pytest.fail("expired lookup ran git"),
        )


@pytest.mark.parametrize(
    "stderr,stdout,expected",
    [
        ("controlled stderr", "hidden stdout", "controlled stderr"),
        ("", "controlled stdout", "controlled stdout"),
        ("x" * 2100 + "tail", "", "x" * 1996 + "tail"),
    ],
)
def test_claude_process_failure_is_a_typed_refusal(tmp_path, stderr, stdout, expected):
    import subprocess

    launcher = load_launcher()

    def fail(args, **kwargs):
        raise subprocess.CalledProcessError(7, args, output=stdout, stderr=stderr)

    with pytest.raises(launcher.ReviewFailure) as failure:
        launcher.launch(rendered_assignment(tmp_path), runner=fail)
    assert failure.value.refusal.id == launcher.ErrorId.ATM_UNAVAILABLE
    assert f"Claude review exited 7: {expected}" in str(failure.value)
    if len(stderr) > 2000:
        assert "x" * 2001 not in str(failure.value)


@pytest.mark.parametrize("kind", ["timeout", "exit"])
def test_worktree_process_failure_is_a_typed_refusal(tmp_path, kind):
    import subprocess

    launcher = load_launcher()

    def fail(branch):
        if kind == "timeout":
            raise subprocess.TimeoutExpired(["git", "worktree", "list"], 8)
        raise subprocess.CalledProcessError(128, ["git", "worktree", "list"])

    with pytest.raises(launcher.ReviewFailure) as failure:
        launcher.launch(
            rendered_assignment(tmp_path),
            lookup=fail,
            runner=lambda *a, **k: pytest.fail("failed lookup launched review"),
        )
    assert failure.value.refusal.id == launcher.ErrorId.ATM_UNAVAILABLE
    assert "Git worktree lookup failed" in str(failure.value)


@pytest.mark.parametrize("point", ["parse", "lookup", "runner"])
def test_review_os_errors_are_typed_refusals(tmp_path, point):
    launcher = load_launcher()

    def fail(*args, **kwargs):
        raise OSError("controlled executable unavailable")

    path = (
        tmp_path / "missing.xml" if point == "parse" else rendered_assignment(tmp_path)
    )
    options = {"lookup": fail} if point == "lookup" else {"runner": fail}
    with pytest.raises(launcher.ReviewFailure) as failure:
        launcher.launch(path, **options)
    expected = (
        launcher.ErrorId.PHASE_CONFIG_INVALID
        if point == "parse"
        else launcher.ErrorId.ATM_UNAVAILABLE
    )
    assert failure.value.refusal.id == expected
    assert (
        "review input parse failed" in str(failure.value)
        if point == "parse"
        else "controlled executable unavailable" in str(failure.value)
    )
