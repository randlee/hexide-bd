"""Deterministic phase using the shipped formula previews and simple hooks."""

import importlib.util
import json
import subprocess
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
    "ownership_131", ROOT / "tests/fixtures/ownership_hook_131.py"
)
ownership = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ownership)
SHA = "0123456789abcdef0123456789abcdef01234567"


def test_phase_pours_assigns_and_closes(repo):
    root, _ = repo
    (root / ".atm-bd").mkdir(exist_ok=True)
    (root / ".atm-bd/phase-bo.toml").write_text('external_repo = "."\n')
    cache = FakeCache([])
    records, assigned, closed, pours = {}, [], [], []
    members = {
        "members": [
            {"name": n, "extra": {"max_tasks": 3 if n == "qa" else 1}}
            for n in ("dev", "qa", "review", "arch")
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
                row(id, parent=parent, blockers=blockers, assignee=agent),
                stage=Stage.parse(stage),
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
            payload["request"]["message_source"] = {
                "Inline": "```json\n"
                + json.dumps(
                    (findings_for or {"findings": []})
                    if "stage:qa" in records[ident]["labels"]
                    else {"fixed": SHA}
                )
                + "\n```"
            }
            if "stage:qa" in records[ident]["labels"]:
                result = json.loads(qa.run(json.dumps(payload), root, runner))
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
        "worktree": "/tmp/work",
        "base_commit": SHA,
        "work": [
            {"id": "work", "title": "work", "description": "work", "assignee": "dev"}
        ],
    }
    _, steps = pour("hexide-wave", variables)
    add("phase-1", "phase", "arch")
    for ident, step in steps.items():
        add(ident, "dev", step["assignee"], parent="phase-1", source=step)
    end_vars = {
        "mode": "normal",
        "phase": "bo",
        "wave": "1",
        "quality": "qa",
        "reduce": [],
        "base_commit": SHA,
        "frozen_commit": SHA,
        "reviewer": "review",
        "architect": "arch",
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
            "qa" if ident == "quality_wave_review" else "review",
            step["assignee"],
            parent="phase-1",
            blockers=blockers,
            source=step,
        )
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
                "assignee": "dev",
            }
        ],
    )
    _, fix_steps = pour("hexide-wave", variables)
    add("sprint-2", "phase", "arch", blockers=("fix_1",), wave="wave:2")
    for ident, step in fix_steps.items():
        add(ident, "dev", step["assignee"], wave="wave:2", source=step)
    add("done-child", "dev", "dev", parent="sprint-2", wave="wave:2")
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
