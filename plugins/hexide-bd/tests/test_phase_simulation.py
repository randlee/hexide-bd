"""Deterministic phase using the shipped formula previews and simple hooks."""

import json
import os
import subprocess
import sys
import zipfile
from importlib.metadata import version

import pytest
from dataclasses import replace
from pathlib import Path

from atm_bd_types import Hook, Stage, Status
from test_wave_end_formula import preview, repo  # noqa: F401 - pytest fixture
from test_simple_cron_diagram import FakeCache, cron, controlled_commands, row  # noqa: F401 - autouse fixture controls external commands
from test_hexide_close_dispatch import (
    close,
    envelope,
    routed,
    template as route_template,
)
from test_qa_close_diagram import qa
from test_task_start_hook import request

ROOT = Path(__file__).parents[1]
from hexide_test_support import load

ownership = load("task_start_hook_impl")
assignment = load("task_assign_hook_impl")
SHA = "0123456789abcdef0123456789abcdef01234567"


@pytest.mark.parametrize("mode", ["lite", "swarm"])
def test_phase_pours_assigns_and_closes(
    repo, mode, monkeypatch, staged_source, build_wheel, prepare_install
):
    root, _ = repo
    from atm_bd import atm, cli, plugins

    env = prepare_install(root, root / "fixtures")
    for key in ("HOME", "PATH", "UV_CACHE_DIR"):
        monkeypatch.setenv(key, env[key])
    unpacked = root / "wheel"
    built = build_wheel(staged_source)
    with zipfile.ZipFile(built) as wheel:
        wheel.extractall(unpacked)
    monkeypatch.syspath_prepend(str(unpacked))
    from atm_bd.venvs import environment

    venv = environment("hexide-bd", built.name.split("-")[1])
    subprocess.run(
        ["uv", "venv", "--offline", "--python", sys.executable, str(venv)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [
            "uv",
            "pip",
            "install",
            "--offline",
            "--no-deps",
            "--python",
            str(venv / "bin/python"),
            str(built),
            os.environ.get("ATM_BD_WHEEL", f"atm-bd=={version('atm-bd')}"),
        ],
        check=True,
        capture_output=True,
    )
    profile = f"hexide-bd-{mode}"
    plugins.install(profile, root)
    (root / ".atm-bd/phase-bo.toml").write_text(
        f'phase = "bo"\nteam = "t"\nphase-lead = "lead"\n[plugin]\nprofile = "{profile}"\n'
    )
    scripts = root / ".claude/skills" / profile / "scripts"
    lifecycle = []
    monkeypatch.setenv("ATM_IDENTITY", "lead")
    # Public lifecycle test seam requested: https://github.com/randlee/atm-bd/issues/409
    monkeypatch.setattr(atm, "validate_phase_lead", lambda *_: None)
    # Public lifecycle test seam requested: https://github.com/randlee/atm-bd/issues/409
    monkeypatch.setattr(
        atm, "run_commands", lambda commands, *_: lifecycle.extend(commands)
    )
    dev_agent = "dev" if mode == "lite" else "swarm-dev"
    cache = FakeCache([])
    records, assigned, closed, pours = {}, [], [], []
    members = {
        "members": [
            {"name": n, "extra": {"max_tasks": 3 if n == "qa" else 1}}
            for n in (dev_agent, "qa", "review", "arch", "lead")
        ]
    }
    cron_envelope = {"phase": "bo", "team": "t", "caller": {"identity": "lead"}}

    def read_atm(*args):
        return members if args[1] == "members" else []

    def runner(args, **kwargs):
        if tuple(args[:2]) == ("bd", "show"):
            items = [records[i] for i in args[2:-1] if i in records]
            return subprocess.CompletedProcess(args, 0, json.dumps(items), "")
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
                template=source["metadata"]["template"] if source else None,
                metadata=source["metadata"] if source else {},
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
        cache.reader(read_atm)
        reply = cron.run(
            cron_envelope,
            lambda bead: cron.worktree_values(bead, lambda b: f"/worktrees/{b}"),
        )
        for action in reply.get("atm-action", []):
            ident, agent = (
                action["request"]["task_id"],
                action["request"]["to"]["agent"],
            )
            source = action["request"]["message_source"]
            template = source["Template"]
            assert template["explicit_values"]["assigned_by"] == "hexide-bd-lite.cron"
            varfile = root / "vars.json"
            varfile.write_text(json.dumps(template["explicit_values"]))
            out = subprocess.run(
                [
                    "sc-compose",
                    "validate",
                    "--file",
                    template["canonical_template_path"],
                    "--var-file",
                    str(varfile),
                    "--check-render",
                    "--strict",
                    "--json",
                ],
                capture_output=True,
                text=True,
            )
            assert json.loads(out.stdout)["payload"]["valid"], (ident, out.stdout)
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
                payload["request"]["message_source"] = (
                    source
                    if hook == Hook.TASK_ASSIGN
                    else route_template("task-start", {"phase": "bo"})
                )
                result = json.loads(routed(json.dumps(payload), root, runner))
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
            close_source = payload["request"]["message_source"]["Template"]
            close_source["explicit_values"]["phase"] = "bo"
            payload["request"]["message_source"] = route_template(
                "qa-close" if "stage:qa" in records[ident]["labels"] else "dev-close",
                close_source["explicit_values"],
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

    variables = {
        "phase": "bo",
        "wave": "1",
        "branch": "wave/1",
        "base_commit": SHA,
        "work": [
            {
                "id": "work",
                "title": "work",
                "description": "work",
                "dev": dev_agent,
                "line_budget": 12,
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
        "wave": "1",
        "qa": "qa",
        "reduce": [],
        "base_commit": SHA,
        "frozen_commit": SHA,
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
        work=[
            {
                "id": "fix_1",
                "title": "fix",
                "description": "fix finding-1",
                "dev": dev_agent,
                "line_budget": 12,
                "stage": "fix",
            },
            {
                "id": "done_child",
                "title": "work",
                "description": "work",
                "dev": dev_agent,
                "line_budget": 12,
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
    assert lifecycle[-2:] == [
        ["atm", "hook", "disable", "--phase", "bo"],
        ["atm", "cron", "end", "--phase", "bo"],
    ]
