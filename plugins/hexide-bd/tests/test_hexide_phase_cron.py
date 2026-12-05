"""Controlled-input tests for the phase cron and its cache/ATM adapter."""

import ast
import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "skills/hexide-bd/scripts/hexide_phase_cron.py"
spec = importlib.util.spec_from_file_location("hexide_phase_cron", SCRIPT)
cron = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cron
spec.loader.exec_module(cron)
CONFIG = {
    "phase": "p",
    "root": "root",
    "lead": "lead",
    "integration_branch": "integrate/p",
}
TEMPLATES = {stage: "dev.xml" for stage in cron.STAGES}


def row(
    bid,
    stage="dev",
    agent="dev",
    status="open",
    priority=2,
    blockers=(),
    parent=None,
    **meta,
):
    return {
        "bead": {
            "id": bid,
            "status": status,
            "priority": priority,
            "labels": [f"stage:{stage}"],
            "assignee": agent,
            "metadata": meta,
            "dependencies": []
            if parent is None
            else [{"type": "parent-child", "depends_on_id": parent}],
        },
        "blocked": list(blockers),
    }


def decide(rows, tasks=(), roles=None, gates=None, **kwargs):
    rows = [row("root", stage="phase"), *rows]
    return cron.decide(
        rows,
        tasks,
        roles or {"dev": "dev", "lead": "lead", "quality-mgr": "qa"},
        {r["bead"]["id"]: True for r in rows} if gates is None else gates,
        CONFIG,
        TEMPLATES,
        **kwargs,
    )


def test_priority_order_and_two_open_task_cap_include_assignments_in_pass():
    actions, _ = decide(
        [row("low", priority=3), row("first", priority=0), row("second", priority=1)]
    )
    assert [a["id"] for a in actions] == ["first", "second"]


@pytest.mark.parametrize("state", ["assigned", "active", "queued"])
def test_every_open_task_counts_even_without_a_bead_id(state):
    tasks = [{"task_id": "unrelated", "assignee": "dev", "state": state}]
    actions, _ = decide([row("a"), row("b")], tasks)
    assert [a["id"] for a in actions] == ["a"]


def test_completed_tasks_do_not_consume_capacity_but_same_open_task_is_not_assigned_again():
    tasks = [
        {"task_id": "a", "assignee": "dev", "state": "active"},
        {"task_id": "b", "assignee": "dev", "state": "complete"},
    ]
    actions, _ = decide([row("a"), row("b")], tasks)
    assert [a["id"] for a in actions] == ["b"]


def test_no_crate_cap_and_quality_manager_is_uncapped_for_qa_and_review():
    rows = [
        row(
            f"qa-{n}",
            stage="qa" if n % 2 else "review",
            agent="quality-mgr",
            module="same",
        )
        for n in range(4)
    ]
    actions, _ = decide(rows)
    assert len(actions) == 4
    assert all(a["to"] == "quality-mgr" for a in actions)


def test_qa_uses_the_pour_named_reviewer_and_the_normal_task_cap():
    actions, _ = decide(
        [row("a", stage="qa"), row("b", stage="review"), row("c", stage="qa")]
    )
    assert [a["id"] for a in actions] == ["a", "b"]
    assert all(a["to"] == "dev" for a in actions)


def test_missing_assignee_is_reported_without_choosing_a_replacement():
    actions, reports = decide([row("a", agent="absent")])
    assert actions == []
    assert "absent" in reports[0]


def test_held_wave_does_not_stop_unrelated_work_or_consume_a_slot():
    actions, reports = decide(
        [row("a"), row("b"), row("c")],
        gates={"a": "merge conflict", "b": True, "c": True},
    )
    assert [a["id"] for a in actions] == ["b", "c"]
    assert "merge conflict" in reports[0]


def test_blocked_closed_and_subtask_beads_do_not_dispatch():
    actions, _ = decide(
        [
            row("a", blockers=["missing"]),
            row("b", status="closed"),
            row("c", stage="subtask"),
        ]
    )
    assert actions == []


def test_missing_task_snapshot_and_closed_phase_do_not_dispatch():
    assert decide([row("a")], tasks=None)[0] == []
    assert (
        cron.decide(
            [row("root", status="closed"), row("a")],
            [],
            {"dev": "dev"},
            {"a": True},
            CONFIG,
            TEMPLATES,
        )[0]
        == []
    )


@pytest.mark.parametrize(
    "land",
    [
        None,
        {"state": "pending"},
        {"state": "failing"},
        {"state": "passing", "head": "old", "top_head": "current"},
    ],
)
def test_land_holds_without_passing_current_top_head(land):
    actions, reports = decide([row("land", stage="land", agent="other")], land=land)
    assert actions == []
    assert "LAND held" in reports[0]


def test_land_passing_current_top_head_assigns_to_lead_and_counts_lead_tasks():
    land = {
        "state": "passing",
        "head": "current",
        "top_head": "current",
        "pr_number": 42,
    }
    actions, _ = decide([row("land", stage="land", agent="other")], land=land)
    assert actions[0]["to"] == "lead"
    assert actions[0]["vars"]["pr_number"] == 42
    tasks = [
        {"task_id": str(n), "assignee": "lead", "state": "active"} for n in range(2)
    ]
    assert decide([row("land", stage="land")], tasks, land=land)[0] == []


def test_inherited_metadata_is_preserved_with_child_overrides_and_worktree_alias():
    rows = [
        row(
            "feature",
            stage="feature",
            module="crate",
            paths=["src"],
            commands="cargo test",
            worktree="/wave",
        ),
        row("dev", parent="feature", module="override"),
    ]
    actions, _ = decide(rows)
    values = actions[0]["vars"]
    assert {
        k: values[k] for k in ("module", "paths", "commands", "worktree_path", "lead")
    } == {
        "module": "override",
        "paths": ["src"],
        "commands": "cargo test",
        "worktree_path": "/wave",
        "lead": "lead",
    }


def test_action_preserves_template_bytes_metadata_and_sender(tmp_path):
    template = tmp_path / "dev.xml"
    template.write_text("task")
    assignment = {
        "id": "a",
        "to": "dev",
        "template": str(template),
        "vars": {"paths": ["src", "tests"], "worktree_path": "/wave", "task_id": "a"},
    }
    action = cron.action(assignment, {"team": "t"}, CONFIG)
    assert action["command"] == "task.assign" and action["as"] == "lead"
    request = action["request"]
    assert request["task_id"] == "a" and request["to"] == {"agent": "dev", "team": "t"}
    source = request["message_source"]["Template"]
    assert bytes(source["raw_file_bytes"]) == b"task"
    assert source["var_file_values"]["paths"] == "src, tests"
    assert assignment["vars"]["paths"] == ["src", "tests"]


class NativeCache:
    def __init__(self, rows, fail=()):
        self.rows, self.fail, self.calls, self.closed, self.released = (
            rows,
            fail,
            [],
            [],
            False,
        )

    def list(self, phase):
        self.calls.append(phase)
        return {"rows": self.rows}

    def write(self, bid, *args):
        if bid in self.fail:
            raise RuntimeError("controlled close failure")
        self.closed.append(bid)

    def close(self):
        self.released = True


def run(tmp_path, monkeypatch, rows, fail=(), hook="cron.tick"):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text('root = "root"\nlead = "lead"\n')
    native = NativeCache(rows, fail)
    from atm_bd.beads import Cache

    cache = Cache("p", native)
    reads = []

    def read(*argv):
        reads.append(argv)
        return (
            []
            if argv[1] == "task"
            else {"members": [{"name": "dev", "agent_type": "dev"}]}
        )

    reply = cron.run(
        {"phase": "p", "team": "t", "hook": hook},
        lambda _: cache,
        read,
        lambda rows, config: {v["bead"]["id"]: True for v in rows},
    )
    return native, reads, reply


def test_adapter_reads_one_cache_snapshot_and_closes_parents_before_releasing_work(
    tmp_path, monkeypatch
):
    rows = [
        row("root", stage="phase"),
        row("parent", stage="feature", parent="root"),
        row("done", status="closed", parent="parent"),
        row("released", blockers=["parent"], parent="root"),
    ]
    native, reads, reply = run(tmp_path, monkeypatch, rows)
    assert native.calls == ["p"] and native.closed == ["parent"] and native.released
    assert [a["request"]["task_id"] for a in reply["atm-action"]] == ["released"]
    assert reads[0] == ("atm", "task", "list", "--all", "--json")
    assert rows[1]["bead"]["status"] == "open"  # Never mutate the snapshot in place.


def test_failed_parent_close_does_not_release_blocked_work(tmp_path, monkeypatch):
    rows = [
        row("root", stage="phase"),
        row("parent", stage="feature", parent="root"),
        row("done", status="closed", parent="parent"),
        row("blocked", blockers=["parent"], parent="root"),
    ]
    native, _, reply = run(tmp_path, monkeypatch, rows, fail={"parent"})
    assert native.closed == [] and native.released
    assert "atm-action" not in reply
    assert reply["cron-output"][0]["kind"] == "error"


def test_stop_and_closed_phase_never_read_atm_or_dispatch(tmp_path, monkeypatch):
    native, reads, reply = run(
        tmp_path, monkeypatch, [row("root", status="closed")], hook="cron.stop"
    )
    assert reply == {"stop": True} and reads == [] and native.released


def test_each_cron_function_is_within_the_agreed_line_budget():
    for node in ast.parse(SCRIPT.read_text()).body:
        if isinstance(node, ast.FunctionDef):
            assert node.end_lineno - node.lineno + 1 <= 100, node.name
