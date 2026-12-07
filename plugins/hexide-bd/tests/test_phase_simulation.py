"""Deterministic phase using the shipped formula previews and simple hooks."""

import importlib.util
import json
import subprocess
import shutil
from types import SimpleNamespace

import pytest
from dataclasses import replace
from pathlib import Path

from atm_bd_types import Hook, Stage, Status
from test_wave_end_formula import preview, repo  # noqa: F401 - pytest fixture
from test_simple_cron_diagram import FakeCache, cron, row
from test_hexide_close_dispatch import close, envelope
from test_qa_close_diagram import qa
from test_task_start_hook import request

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location(
    "task_start_hook_impl", ROOT / "task_start_hook_impl.py"
)
ownership = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ownership)
SHA = "0123456789abcdef0123456789abcdef01234567"


@pytest.mark.parametrize("mode", ["lite", "swarm"])
def test_phase_pours_assigns_and_closes(repo, mode, monkeypatch):
    root, _ = repo
    (root / ".atm-bd").mkdir(exist_ok=True)
    (root / ".atm-bd/phase-bo.toml").write_text('external_repo = "."\n')
    from atm_bd import cli
    from test_phase_template import profile

    scripts = root / ".claude/skills/hexide-bd-lite/scripts"
    shutil.copytree(ROOT / "skills/hexide-bd-lite/scripts", scripts)
    config = SimpleNamespace(phase="bo", team="t", phase_lead="lead")
    context = SimpleNamespace(config=config, beads_repo=root, profile="hexide-bd-lite")
    loaded = SimpleNamespace(profile=profile.PhaseProfile(), context=context)
    lifecycle = []
    monkeypatch.setenv("ATM_IDENTITY", "lead")
    monkeypatch.setattr(cli, "_config", lambda *_: (config, root))
    monkeypatch.setattr(cli, "_load_profile", lambda *_: loaded)
    monkeypatch.setattr(cli, "_preflight", lambda *_, **__: None)
    monkeypatch.setattr(cli, "_record_installed_python", lambda *_: None)
    monkeypatch.setattr(cli, "_run", lambda commands, *_: lifecycle.extend(commands))
    monkeypatch.setattr(cli.phase, "load_identity_for_stop", lambda *_: ("bo", "t"))
    monkeypatch.setattr(cli.phase, "load", lambda *_, **__: config)
    monkeypatch.setattr(
        cli.atm, "disable_phase", lambda *args: lifecycle.append(["disable", *args[:2]])
    )
    dev_agent = "dev" if mode == "lite" else "swarm-dev"
    cache = FakeCache([])
    records, assigned, closed, pours = {}, [], [], []
    members = {
        "members": [
            {"name": n, "extra": {"max_tasks": 3 if n == "qa" else 1}}
            for n in (dev_agent, "qa", "review", "arch")
        ]
    }
    cron_envelope = {"phase": "bo", "team": "t", "caller": {"identity": "lead"}}

    def read_atm(*args):
        return members if args[1] == "members" else []

    def runner(args, **kwargs):
        if args[:2] == ("bd", "show"):
            item = records.get(args[2])
            return subprocess.CompletedProcess(
                args,
                0 if item else 1,
                json.dumps([item]) if item else "",
                "no issue found",
            )
        if args[0] == "git":
            return subprocess.CompletedProcess(args, 0, "", "")
        if args[:2] == ("atm", "list"):
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps({"bucket_counts": {"unread": 0, "pending_ack": 0}}),
                "",
            )
        raise AssertionError(args)

    def pour(name, variables, parent=None):
        graph, steps = preview(repo, name, variables, parent=parent)
        pours.append(name)
        return graph, steps

    def add(id, stage, agent, parent=None, blockers=(), wave="wave:1", source=None):
        cache.rows.append(
            replace(
                row(
                    id,
                    parent=parent,
                    blockers=blockers,
                    assignee=None if stage == "phase" else agent,
                    issue_type="epic" if stage == "phase" else "task",
                ),
                stage=Stage.parse(stage),
                prompt=source["metadata"]["prompt"] if source else None,
            )
        )
        records[id] = {
            "id": id,
            "status": "open",
            "assignee": agent,
            "labels": source["labels"] if source else ["stage:" + stage, wave],
            "metadata": source["metadata"] if source else {"phase": "bo"},
        }

    def tick(findings_for=None):
        reply = cron.run(cron_envelope, lambda _: cache, read_atm)
        for action in reply.get("atm-action", []):
            ident, agent = (
                action["request"]["task_id"],
                action["request"]["to"]["agent"],
            )
            source = action["request"]["message_source"]
            assert source == {"File": {"path": records[ident]["metadata"]["prompt"]}}
            assert (
                Path(source["File"]["path"])
                .read_text()
                .lstrip()
                .startswith("<atm-task")
            )
            for hook, caller in ((Hook.TASK_ASSIGN, "lead"), (Hook.TASK_START, agent)):
                payload = request()
                payload.update(
                    hook="task.assign" if hook == Hook.TASK_ASSIGN else "task.start"
                )
                payload["caller"]["identity"] = caller
                payload["request"].update(
                    task_id=ident,
                    caller_identity=caller,
                    to={"agent": agent, "team": "t"},
                )
                result = json.loads(
                    ownership.run(json.dumps(payload), root, runner, hook)
                )
                assert result["result"] == "pass-through"
            assigned.append(ident)
            records[ident]["status"] = "closed"
            payload = envelope({"request": "completed"})
            payload["caller"]["identity"] = agent
            payload["request"].update(task_id=ident, caller_identity=agent)
            payload["request"]["message_source"] = (
                {
                    "Template": {
                        "canonical_template_path": "qa-close.j2",
                        "canonical_template_root": ".",
                        "raw_file_bytes": [],
                        "var_file_values": {},
                        "explicit_values": {
                            "findings": (findings_for or {"findings": []})["findings"]
                        },
                        "environment_values": {},
                    }
                }
                if "stage:qa" in records[ident]["labels"]
                else {"Template": {"explicit_values": {"fixed": SHA}}}
            )
            if "stage:qa" in records[ident]["labels"]:
                result = json.loads(close.run(json.dumps(payload), root, runner))
            else:
                result = json.loads(close.run(json.dumps(payload), root, runner))
            if result["result"] != "not-applicable":
                assert result["result"] == "handled"
            if "atm-action" in result:
                assert [a["command"] for a in result["atm-action"]] == [
                    "task.close",
                    "cron.trigger",
                ]
            closed.append(ident)
            cache.rows = [
                replace(b, status=Status.CLOSED) if b.id == ident else b
                for b in cache.rows
            ]
        for ident in cache.closes:
            if ident in records:
                records[ident]["status"] = "closed"
        cache.rows = [
            replace(b, status=Status.CLOSED) if b.id in cache.closes else b
            for b in cache.rows
        ]
        return reply

    prompt_dir = root / "prompts" / "wave1"
    prompt_dir.mkdir(parents=True)

    def render_prompt(name, ident, path, branch):
        values = {
            "task_id": ident,
            "phase": "bo",
            "phase_lead": "lead",
            "worktree_path": "/wave",
            "base_commit": SHA,
            "branch": branch,
            "module": "example",
            "paths": "src",
            "commands": "test",
            "retry_limit": "1",
            "report_bead": "quality_wave_review",
            "reviewers": [],
            "mode": "normal",
            "reduce": [],
        }
        varfile = root / "prompt-vars.json"
        varfile.write_text(json.dumps(values))
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "sc-compose",
                "render",
                "--strict",
                "--file",
                str(ROOT / "references" / (name + ".xml.j2")),
                "--var-file",
                str(varfile),
                "--output",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

    variables = {
        "phase": "bo",
        "prompt_dir": str(prompt_dir),
        "wave": "1",
        "branch": "wave/1",
        "worktree": "/tmp/work",
        "base_commit": SHA,
        "work": [
            {
                "id": "work",
                "title": "work",
                "description": "work",
                "assignee": dev_agent,
            }
        ],
    }
    _, steps = pour("hexide-wave", variables)
    add("phase-1", "phase", "arch")
    cache.rows[-1] = replace(cache.rows[-1], status=Status.IN_PROGRESS)
    records["phase-1"]["status"] = "in_progress"
    for ident, step in steps.items():
        add(ident, "dev", step["assignee"], parent="phase-1", source=step)
    end_vars = {
        "mode": "normal",
        "phase": "bo",
        "branch": "wave/1",
        "prompt_dir": str(prompt_dir),
        "wave": "1",
        "quality": "qa",
        "reduce": [],
        "base_commit": SHA,
        "frozen_commit": SHA,
        "reviewer": "review",
        "architect": "arch",
        "phase_lead": "lead",
        "report_bead": "quality_wave_review",
    }
    _, end_steps = pour("hexide-wave-end", end_vars, parent="phase-1")
    from atm_bd import relations

    targets = [
        "quality_wave_review",
        *[name for name in end_steps if name.startswith("hexide_wave_review_")],
    ]
    sidecar = repo[0] / "formulas/hexide-wave-end.relations.json"
    edges = [
        relation
        for target in targets
        for relation in relations(
            sidecar, {"dev_beads": list(steps), "review_step": target}
        )
    ]
    graph, _ = preview(
        repo, "hexide-wave-end", end_vars, parent="phase-1", extra_relations=edges
    )
    records["finding-1"] = {
        "id": "finding-1",
        "labels": ["stage:finding"],
        "dependencies": [
            {"type": "parent-child", "depends_on_id": "quality_wave_review"}
        ],
    }
    records["declined-finding"] = {
        "id": "declined-finding",
        "labels": ["stage:finding"],
        "dependencies": [
            {"type": "parent-child", "depends_on_id": "quality_wave_review"}
        ],
        "status": "closed",
        "close_reason": "declined: outside the phase scope",
    }
    assert records["declined-finding"]["status"] == "closed"
    assert records["declined-finding"]["close_reason"]
    for ident, step in end_steps.items():
        prefix = "phase-1.wave_end-"
        blockers = tuple(
            edge["to"].removeprefix(prefix)
            for edge in graph["edges"]
            if edge["from"] == prefix + ident and edge["type"] == "blocks"
        )
        add(
            ident,
            {"quality_wave_review": "qa", "hexide_wave_report": "land"}.get(
                ident, "review"
            ),
            step["assignee"],
            parent="phase-1",
            blockers=blockers,
            source=step,
        )
    for ident, step in steps.items():
        render_prompt("dev-assignment", ident, step["metadata"]["prompt"], "wave/1")
    for ident, step in end_steps.items():
        template = (
            "quality-wave-review-assignment"
            if ident == "quality_wave_review"
            else "architect-triage-assignment"
            if ident == "hexide_wave_triage"
            else "land-assignment"
            if ident == "hexide_wave_report"
            else "review-assignment"
        )
        render_prompt(template, ident, step["metadata"]["prompt"], "wave/1")
    cli.start("bo", cwd=root)
    assert any(
        command[:3] == ["atm", "cron", "start"] and str(scripts / "cron.py") in command
        for command in lifecycle
    )
    assert {
        command[3]
        for command in lifecycle
        if command[:3] == ["atm", "hook", "register"]
    } == {"task.close", "task.assign", "task.start"}
    tick()
    assert "work" in closed
    assert not (set(targets) & set(assigned))
    tick({"findings": [{"id": "finding-1"}, {"id": "declined-finding"}]})
    tick({"findings": [{"id": "finding-1"}, {"id": "declined-finding"}]})
    variables.update(
        wave="2",
        branch="wave/2",
        prompt_dir=str(root / "prompts" / "wave2"),
        work=[
            {
                "id": "fix_1",
                "title": "fix",
                "description": "fix finding-1",
                "assignee": dev_agent,
                "stage": "fix",
            },
            {
                "id": "done_child",
                "title": "work",
                "description": "work",
                "assignee": dev_agent,
            },
        ],
    )
    _, fix_steps = pour("hexide-wave", variables)
    add("sprint-2", "phase", "arch", blockers=("fix_1",), wave="wave:2")
    for ident, step in fix_steps.items():
        stage = "fix" if "stage:fix" in step["labels"] else "dev"
        add(
            ident,
            stage,
            step["assignee"],
            parent="sprint-2" if ident == "done_child" else None,
            wave="wave:2",
            source=step,
        )
        render_prompt("dev-assignment", ident, step["metadata"]["prompt"], "wave/2")
    for _ in range(6):
        tick({"findings": []})
        if all(
            records[x]["status"] == "closed" for x in ("phase-1", "sprint-2", "fix_1")
        ):
            break
    assert pours == ["hexide-wave", "hexide-wave-end", "hexide-wave"]
    assert set(steps) | set(end_steps) | set(fix_steps) <= set(assigned)
    assert all(
        records[x]["status"] == "closed" for x in ("phase-1", "sprint-2", "fix_1")
    )

    cli.stop("bo", cwd=root)
    assert lifecycle[-1] == ["disable", "t", "bo"]
