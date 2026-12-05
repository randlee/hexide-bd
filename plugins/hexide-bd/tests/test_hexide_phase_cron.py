"""Controlled-input tests for the phase cron and its cache/ATM adapter."""

import ast
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "phase_cron_impl.py"
sys.path.insert(0, str(SCRIPT.parent))
spec = importlib.util.spec_from_file_location("hexide_phase_cron", SCRIPT)
cron = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cron
spec.loader.exec_module(cron)
REAL_PREPARE = cron.prepare_assignments
CONFIG = {
    "phase": "p",
    "root": "root",
    "phase-lead": "lead",
    "integration_branch": "integrate/p",
}
TEMPLATES = {stage: "dev.xml" for stage in cron.STAGES}


@pytest.fixture(autouse=True)
def controlled_assignment_preparation(monkeypatch):
    monkeypatch.setattr(
        cron,
        "prepare_assignments",
        lambda assignments, rows, config, native: (assignments, []),
    )


def install_quality_fixture(tmp_path):
    config = tmp_path / ".claude/project/atm-bd-orchestration.yaml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("reviewers_round1: [req-qa, arch-qa]\n")
    root = tmp_path / ".claude/skills/atm-bd-orchestration"
    for relative in ("roles/quality-mgr.md", "templates/finding-bead.json.j2"):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("controlled fixture")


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
            "metadata": {
                "worktree": "/wave",
                "module": "crate",
                "paths": ["src"],
                "commands": "cargo test",
                "base_commit": "base",
                "frozen_commit": "frozen",
                "report_bead": "findings",
                "wave": "2",
                "mode": "normal",
                **meta,
            },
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


@pytest.mark.parametrize(
    ("wave", "mode", "expected"),
    [
        (1, "normal", ["req-qa", "arch-qa"]),
        (2, "aggressive", ["req-qa", "arch-qa"]),
        (2, "normal", ["rust-qa"]),
        (3, "normal", []),
    ],
)
def test_qa_dispatch_renders_wave_reviewers(
    tmp_path, monkeypatch, wave, mode, expected
):
    import subprocess
    import xml.etree.ElementTree as ET

    install_quality_fixture(tmp_path)
    monkeypatch.chdir(tmp_path)
    qa = row(
        "qa",
        stage="qa",
        agent="quality-agent",
        wave=str(wave),
        mode=mode,
        wave_end_role="quality-wave-review",
    )
    fix = row(
        "fix",
        stage="fix",
        agent="dev",
        wave="2",
        status="closed",
    )
    fix["bead"]["dependencies"].append({"type": "related", "depends_on_id": "finding"})
    finding = row("finding", stage="finding", status="closed")
    finding["bead"]["metadata"]["reviewer"] = "rust-qa"
    actions, reports = cron.decide(
        [row("root", stage="phase"), qa, fix, finding],
        [],
        {"quality-agent": "qa"},
        {"qa": True},
        CONFIG,
        cron.template_map(),
    )
    assert reports == []
    assert actions[0]["vars"]["reviewers"] == expected
    var_file = tmp_path / "vars.json"
    var_file.write_text(json.dumps(actions[0]["vars"]))
    rendered = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            actions[0]["template"],
            "--var-file",
            str(var_file),
        ],
        check=True,
        capture_output=True,
        text=True,
        cwd=SCRIPT.parent,
    )
    assert [
        node.text
        for node in ET.fromstring(rendered.stdout).findall("./reviewers/reviewer")
    ] == expected


def test_unresolved_fix_finding_reports_instead_of_dispatch(tmp_path, monkeypatch):
    install_quality_fixture(tmp_path)
    monkeypatch.chdir(tmp_path)
    qa = row(
        "qa",
        stage="qa",
        agent="qa-agent",
        wave="2",
        mode="normal",
        wave_end_role="quality-wave-review",
    )
    fix = row("fix", stage="fix", wave="2", status="closed", finding_ref="RQA-001")
    actions, reports = cron.decide(
        [row("root", stage="phase"), qa, fix],
        [],
        {"qa-agent": "qa"},
        {"qa": True},
        CONFIG,
        cron.template_map(),
    )
    assert actions == []
    assert (
        len(reports) == 1 and "fix fix has no resolvable related finding" in reports[0]
    )


@pytest.mark.parametrize(
    "missing",
    [
        ".claude/project/atm-bd-orchestration.yaml",
        ".claude/skills/atm-bd-orchestration/roles/quality-mgr.md",
        ".claude/skills/atm-bd-orchestration/templates/finding-bead.json.j2",
    ],
)
def test_missing_quality_install_reports_to_lead(tmp_path, monkeypatch, missing):
    install_quality_fixture(tmp_path)
    (tmp_path / missing).unlink()
    monkeypatch.chdir(tmp_path)
    qa = row(
        "qa",
        stage="qa",
        agent="qa-agent",
        wave="1",
        mode="normal",
        wave_end_role="quality-wave-review",
    )
    actions, reports = cron.decide(
        [row("root", stage="phase"), qa],
        [],
        {"qa-agent": "qa"},
        {"qa": True},
        CONFIG,
        cron.template_map(),
    )
    assert actions == []
    assert (
        len(reports) == 1
        and "atm-bd-orchestration quality-mgr not installed" in reports[0]
    )


def test_finding_missing_reviewer_reports_instead_of_dispatch(tmp_path, monkeypatch):
    install_quality_fixture(tmp_path)
    monkeypatch.chdir(tmp_path)
    qa = row(
        "qa",
        stage="qa",
        agent="qa-agent",
        wave="2",
        mode="normal",
        wave_end_role="quality-wave-review",
    )
    fix = row("fix", stage="fix", wave="2", status="closed")
    fix["bead"]["dependencies"].append({"type": "related", "depends_on_id": "finding"})
    finding = row("finding", stage="finding", status="closed")

    actions, reports = cron.decide(
        [row("root", stage="phase"), qa, fix, finding],
        [],
        {"qa-agent": "qa"},
        {"qa": True},
        CONFIG,
        cron.template_map(),
    )
    assert actions == []
    assert len(reports) == 1 and "has no reviewer" in reports[0]


def test_full_roster_missing_reports_instead_of_dispatch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    qa = row(
        "qa",
        stage="qa",
        agent="qa-agent",
        wave="1",
        mode="normal",
        wave_end_role="quality-wave-review",
    )
    actions, reports = cron.decide(
        [row("root", stage="phase"), qa],
        [],
        {"qa-agent": "qa"},
        {"qa": True},
        CONFIG,
        cron.template_map(),
    )
    assert actions == []
    assert (
        len(reports) == 1
        and "atm-bd-orchestration quality-mgr not installed" in reports[0]
    )


def test_uncapped_capacity_follows_qa_role_not_agent_name():
    rows = [row(f"a-{i}", stage="qa", agent="role-qa") for i in range(3)]
    tasks = [{"task_id": "old", "assignee": "role-qa", "state": "active"}]
    actions, _ = decide(rows, tasks=tasks, roles={"role-qa": "qa"})
    assert len(actions) == 3
    rows = [row(f"b-{i}", stage="qa", agent="quality-mgr") for i in range(3)]
    actions, _ = decide(
        rows,
        tasks=[{"task_id": "old", "assignee": "quality-mgr", "state": "active"}],
        roles={"quality-mgr": "dev", "real-qa": "qa"},
    )
    assert len(actions) == 1


def test_plain_qa_dispatches_without_wave_end_fields():
    qa = row("plain-qa", stage="qa", agent="qa-agent")
    for key in ("wave", "mode", "frozen_commit", "report_bead", "wave_end_role"):
        qa["bead"]["metadata"].pop(key, None)
    actions, reports = cron.decide(
        [row("root", stage="phase"), qa],
        [],
        {"qa-agent": "qa"},
        {"plain-qa": True},
        CONFIG,
        cron.template_map(),
    )
    assert reports == []
    assert actions[0]["id"] == "plain-qa"
    assert actions[0]["template"] == cron.template_map()["qa"]


def test_wave_quality_assignee_must_be_a_qa_role_member(tmp_path, monkeypatch):
    install_quality_fixture(tmp_path)
    monkeypatch.chdir(tmp_path)
    qa = row("qa", stage="qa", agent="dev", wave_end_role="quality-wave-review")
    actions, reports = decide([qa], roles={"dev": "dev", "qa-agent": "qa"})
    assert actions == []
    assert len(reports) == 1 and "must have the qa role" in reports[0]


def test_missing_qa_role_reports_to_lead():
    actions, reports = decide(
        [row("qa", stage="qa", agent="someone")], roles={"someone": "dev"}
    )
    assert actions == []
    assert len(reports) == 1 and "no roster member has the qa role" in reports[0]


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


def test_next_wave_dev_assigns_with_red_ci_while_only_land_is_held():
    red_ci = {"state": "failing", "head": "frozen-wave-n", "top_head": "frozen-wave-n"}
    actions, reports = decide(
        [row("wave-n-plus-1-dev", wave="n+1"), row("land", stage="land")],
        land=red_ci,
    )
    assert [action["id"] for action in actions] == ["wave-n-plus-1-dev"]
    assert actions[0]["to"] == "dev"
    assert len(reports) == 1 and "LAND held" in reports[0]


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
        k: values[k]
        for k in ("module", "paths", "commands", "worktree_path", "phase_lead")
    } == {
        "module": "override",
        "paths": ["src"],
        "commands": "cargo test",
        "worktree_path": "/wave",
        "phase_lead": "lead",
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
    assert request["task_id"] == "a" and request["to"] == {"agent": "dev"}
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

    def drain(self, timeout, count):
        assert (timeout, count) == (20, 25)

    def unannounced_escalations(self):
        return []

    def sync(self, phase, timeout):
        assert (phase, timeout) == ("p", 4)
        return {}

    def list(self, phase):
        self.calls.append(phase)
        return {"rows": self.rows}

    def get(self, bid):
        return {
            "row": next(view for view in self.rows if view["bead"]["id"] == bid),
            "pending": 0,
        }

    def write(self, bid, *args):
        if bid in self.fail:
            raise RuntimeError("controlled close failure")
        self.closed.append(bid)

    def close(self):
        self.released = True


def run(tmp_path, monkeypatch, rows, fail=(), hook="cron.tick", members=None):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    native = NativeCache(rows, fail)
    from hexide_cron_cache import Cache

    cache = Cache("p", native)
    reads = []

    def read(*argv):
        assert os.environ.get("ATM_IDENTITY") == "tick-caller"
        reads.append(argv)
        return (
            []
            if argv[1] == "task"
            else {
                "members": members
                if members is not None
                else [{"name": "dev", "agent_type": "dev"}]
            }
        )

    reply = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": hook,
            "caller": {"identity": "tick-caller"},
        },
        lambda _: cache,
        read,
        lambda rows, config: {v["bead"]["id"]: True for v in rows},
    )
    return native, reads, reply


def test_retry_rotation_waits_for_report_and_clears_confirmed():
    from atm_bd.cron import _assignment_retry_actions
    from atm_bd_types import Assign, AssignVars

    actions = [
        Assign(bid, "dev", bid, "template", AssignVars(bid, "p", "hexide"))
        for bid in ("a", "b")
    ]
    first, retries, held, selected = _assignment_retry_actions(
        actions, set(), set(), None
    )
    assert [a.bead_id for a in first] == ["a", "b"]
    assert edge_by_id("retry.fresh")["to"] == "emit"
    report, retries, held, selected = _assignment_retry_actions(
        actions, {"a", "b"}, set(), None
    )
    assert report == [] and held == {"a", "b"} and retries == held
    assert edge_by_id("retry.report")["to"] == "emit"
    one, retries, held, selected = _assignment_retry_actions(
        actions, set(), retries, None
    )
    assert [a.bead_id for a in one] == ["a"] and selected == "a"
    two, retries, held, selected = _assignment_retry_actions(
        actions, set(), retries, "a"
    )
    assert [a.bead_id for a in two] == ["b"] and selected == "b"
    assert edge_by_id("retry.rotate")["to"] == "emit"
    _, retries, _, _ = _assignment_retry_actions([], {"a"}, retries, "b")
    assert not retries


def test_tick_reports_unconfirmed_before_retrying(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    from hexide_cron_cache import Cache

    rows = [row("root", stage="phase"), row("work")]
    envelope = {
        "phase": "p",
        "team": "t",
        "hook": "cron.tick",
        "caller": {"identity": "lead"},
    }

    def tick():
        return cron.run(
            envelope,
            lambda _: Cache("p", NativeCache(rows)),
            lambda *args: (
                []
                if args[1] == "task"
                else {"members": [{"name": "dev", "agent_type": "dev"}]}
            ),
            lambda rows, config: {"work": True},
        )

    first = tick()
    assert first["atm-action"][0]["request"]["task_id"] == "work"
    second = tick()
    assert (
        second["result"] == "pass-through"
        and "not confirmed" in second["cron-output"][0]["body"]
    )
    third = tick()
    assert third["atm-action"][0]["request"]["task_id"] == "work"


def test_tick_performs_real_assignment_preparation(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from hexide_cron_cache import Cache
    import atm_bd.assignment as prepare_module

    monkeypatch.setattr(cron, "prepare_assignments", REAL_PREPARE)
    monkeypatch.setitem(
        sys.modules, "bd_cache_rs", SimpleNamespace(CacheError=RuntimeError)
    )
    recorded = []
    monkeypatch.setattr(
        prepare_module, "record_phase", lambda *args: recorded.append(args)
    )
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    native = NativeCache([row("root", stage="phase"), row("dev")])
    reply = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
        lambda *args: (
            []
            if args[1] == "task"
            else {"members": [{"name": "dev", "agent_type": "dev"}]}
        ),
        lambda rows, config: {"dev": True},
    )
    assert reply["atm-action"][0]["request"]["task_id"] == "dev"
    assert recorded == [(tmp_path, "dev", "root")]


def test_prepare_records_phase_through_real_cache_store(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import atm_bd.assignment as prepare_module

    monkeypatch.setitem(
        sys.modules, "bd_cache_rs", SimpleNamespace(CacheError=RuntimeError)
    )
    recorded = []
    monkeypatch.setattr(
        prepare_module, "record_phase", lambda *args: recorded.append(args)
    )
    monkeypatch.chdir(tmp_path)
    native = NativeCache([row("dev")])
    ready, errors = REAL_PREPARE(
        [{"id": "dev", "to": "dev"}], native.rows, CONFIG, native
    )
    assert ready == [{"id": "dev", "to": "dev"}] and errors == []
    assert recorded == [(tmp_path, "dev", "root")]


def test_prepare_refuses_blocked_bead_before_assigning(tmp_path, monkeypatch):
    from types import SimpleNamespace
    import atm_bd.assignment as prepare_module

    monkeypatch.setitem(
        sys.modules, "bd_cache_rs", SimpleNamespace(CacheError=RuntimeError)
    )
    monkeypatch.chdir(tmp_path)
    native = NativeCache([row("dev", blockers=["blocker"])])
    ready, errors = REAL_PREPARE(
        [{"id": "dev", "to": "dev"}], native.rows, CONFIG, native
    )
    assert ready == [] and len(errors) == 1
    assert "blocker" in errors[0] and native.closed == []


def test_review_stage_is_decoded_and_prepared(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from atm_bd_types import Stage
    from hexide_cron_cache import Cache
    import atm_bd.assignment as prepare_module

    monkeypatch.setitem(
        sys.modules, "bd_cache_rs", SimpleNamespace(CacheError=RuntimeError)
    )
    recorded = []
    monkeypatch.setattr(
        prepare_module, "record_phase", lambda *args: recorded.append(args)
    )
    monkeypatch.chdir(tmp_path)
    native = NativeCache([row("review", stage="review", agent="reviewer")])
    assert Cache("p", native).list()[0].stage == Stage.REVIEW
    ready, errors = REAL_PREPARE(
        [{"id": "review", "to": "reviewer"}], native.rows, CONFIG, native
    )
    assert ready == [{"id": "review", "to": "reviewer"}] and errors == []
    assert recorded == [(tmp_path, "review", "root")]
    assert edge_by_id("prepare.ready")["to"] == "retry"


def test_prepare_routes_review_through_shared_preparation(monkeypatch):
    from types import SimpleNamespace

    native = object()
    calls = []
    monkeypatch.setattr(cron, "CacheStore", lambda cache, phase: (cache, phase))

    def prepare(store, owner, bid, agent, caller, *, stages):
        calls.append((store, bid, agent, caller, stages))
        return bid != "blocked"

    monkeypatch.setattr(cron, "prepare_assignment", prepare)
    assignments = [{"id": bid, "to": "dev"} for bid in ("dev", "review", "blocked")]
    rows = [row("dev"), row("review", stage="review"), row("blocked")]
    ready, problems = REAL_PREPARE(assignments, rows, CONFIG, native)
    assert [a["id"] for a in ready] == ["dev", "review"]
    assert [c[1] for c in calls] == ["dev", "review", "blocked"] and len(problems) == 1
    from atm_bd_types import Stage

    assert Stage.REVIEW in calls[1][4]
    assert edge_by_id("prepare.ready")["to"] == "retry"
    assert edge_by_id("prepare.refused")["to"] == "retry"


def test_output_packing_preserves_unicode_and_bounds():
    items = [{"kind": "error", "body": "é" * 10000} for _ in range(33)]
    packed = cron._pack_output(items)
    assert len(packed) <= 32
    assert all(0 < len(item["body"].encode("utf-8")) <= 65536 for item in packed)
    assert "".join(item["body"] for item in packed) == "\n\n".join(
        item["body"] for item in items
    )


def test_output_too_large_fails_before_escalations_acknowledged(tmp_path, monkeypatch):
    native = NativeCache([row("root", stage="phase")])
    item = {"phase": "p", "bead": "x", "seq": 3, "last_error": "x" * (33 * 65536)}
    native.unannounced_escalations = lambda: [item]
    acknowledged = []
    native.mark_announced = acknowledged.append
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    from hexide_cron_cache import Cache

    reply = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
        lambda *args: [] if args[1] == "task" else {"members": []},
        lambda rows, config: {},
    )
    assert edge_by_id("emit.overflow")["to"] == "error"
    assert not acknowledged
    assert "at most 32" in reply["cron-output"][0]["body"]


def test_journal_failure_uses_diagram_error_edge(tmp_path, monkeypatch):
    native = NativeCache([row("root", stage="phase")])

    def fail(*args):
        raise RuntimeError("controlled drain failure")

    native.drain = fail
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    from hexide_cron_cache import Cache

    reply = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
    )
    assert edge_by_id("journal.failed")["to"] == "error"
    assert "controlled drain failure" in reply["cron-output"][0]["body"]
    assert native.calls == [] and native.released


def test_journal_drains_before_sync_and_reports_escalations(tmp_path, monkeypatch):
    native = NativeCache([row("root", stage="phase")])
    calls = []
    item = {"phase": "p", "bead": "x", "seq": 3, "last_error": "failure"}
    native.drain = lambda timeout, count: calls.append("drain")
    native.unannounced_escalations = lambda: [item]
    native.sync = lambda phase, timeout: (calls.append("sync"), {})[1]
    native.mark_announced = lambda seq: calls.append(("ack", seq))
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    from hexide_cron_cache import Cache

    reply = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
        lambda *args: [] if args[1] == "task" else {"members": []},
        lambda rows, config: {},
    )
    assert edge_by_id("hook.tick")["to"] == "journal"
    assert edge_by_id("journal.ready")["to"] == "phase"
    assert edge_by_id("emit.packed")["to"] == "emitted"
    assert all(
        DIAGRAM["outcomes"][result]["next"] == "prepare"
        for result in ("skip", "hold", "assign")
    )
    assert calls == ["drain", "sync", ("ack", 3)]
    assert "failure" in reply["cron-output"][0]["body"]


@pytest.mark.parametrize(
    ("status", "fails", "edge_id", "expected"),
    [
        ("closed", False, "stop.closed", True),
        ("open", False, "stop.open", False),
        ("open", True, "stop.open", False),
    ],
)
def test_stop_edges_follow_root_and_read_failure(
    tmp_path, monkeypatch, status, fails, edge_id, expected
):
    native = NativeCache([row("root", status=status)])
    if fails:

        def fail(_):
            raise RuntimeError("controlled read failure")

        native.get = fail
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    from hexide_cron_cache import Cache

    result = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.stop",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
    )
    assert edge_by_id("hook.stop")["to"] == "stop-check"
    assert edge_by_id(edge_id)["to"] == ("stop-true" if expected else "stop-false")
    assert result == {"stop": expected}


def test_stop_refuses_pending_closed_root(tmp_path, monkeypatch):
    native = NativeCache([row("root", status="closed")])
    native.get = lambda bid: {"row": native.rows[0], "pending": 1}
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    from hexide_cron_cache import Cache

    result = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.stop",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
    )
    assert edge_by_id("stop.pending")["to"] == "stop-false"
    assert result == {"stop": False}


def test_tick_refreshes_closed_bead_before_deciding(tmp_path, monkeypatch):
    source = [row("root", stage="phase"), row("done", status="open", parent="root")]
    native = NativeCache([])
    native.rows = [
        row("root", stage="phase"),
        row("done", status="open", parent="root"),
    ]
    source[1]["bead"]["status"] = "closed"
    calls = []

    def sync(phase, timeout):
        calls.append((phase, timeout))
        native.rows = source
        return {}

    native.sync = sync
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    from hexide_cron_cache import Cache

    result = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
        lambda *args: [] if args[1] == "task" else {"members": []},
        lambda rows, config: {},
    )
    assert calls == [("p", 4)]
    assert native.closed == ["root"]
    assert result["result"] == "pass-through"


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
    assert (
        native.calls == ["p", "p"] and native.closed == ["parent"] and native.released
    )
    assert [a["request"]["task_id"] for a in reply["atm-action"]] == ["released"]
    assert reads[0] == ("atm", "task", "list", "--all", "--team", "t", "--json")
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


@pytest.mark.parametrize("hook", ["cron.stop", "cron.tick"])
def test_stop_and_closed_phase_never_read_atm_or_dispatch(tmp_path, monkeypatch, hook):
    native, reads, reply = run(
        tmp_path,
        monkeypatch,
        [row("root", status="closed"), row("ready-fix", stage="fix", parent="root")],
        hook=hook,
    )
    expected = {"stop": True} if hook == "cron.stop" else {"result": "pass-through"}
    assert reply == expected and reads == [] and native.released
    assert reply.get("atm-action", []) == []


def test_each_cron_function_is_within_the_agreed_line_budget():
    for node in ast.parse(SCRIPT.read_text()).body:
        if isinstance(node, ast.FunctionDef):
            assert node.end_lineno - node.lineno + 1 <= 100, node.name


@pytest.mark.parametrize(
    "missing", ["worktree", "module", "paths", "commands", "base_commit"]
)
def test_missing_metadata_holds_without_consuming_a_cap_slot(missing):
    actions, reports = decide([row("a", **{missing: None}), row("b"), row("c")])
    assert [a["id"] for a in actions] == ["b", "c"]
    assert missing in reports[0] and "ask the lead" in reports[0]


def test_template_map_uses_existing_dev_for_fix_and_holds_absent_qa_land(tmp_path):
    (tmp_path / "dev-assignment.xml.j2").write_text("dev")
    assert cron.template_map(tmp_path) == {
        "dev": str(tmp_path / "dev-assignment.xml.j2"),
        "fix": str(tmp_path / "dev-assignment.xml.j2"),
    }
    (tmp_path / "qa-assignment.xml.j2").write_text("qa")
    assert cron.template_map(tmp_path)["qa"] == str(tmp_path / "qa-assignment.xml.j2")


@pytest.mark.parametrize(
    "returncode, stdout", [(0, '{"value": 1}'), (1, ""), (0, "not json")]
)
def test_command_uses_bounded_controlled_io(monkeypatch, returncode, stdout):
    import subprocess

    calls = []

    def runner(argv, **kwargs):
        calls.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, returncode, stdout, "controlled error")

    monkeypatch.setattr(cron.subprocess, "run", runner)
    if returncode or stdout == "not json":
        with pytest.raises((RuntimeError, ValueError)):
            cron.command("atm", "members", "--json")
    else:
        assert cron.command("atm", "members", "--json") == {"value": 1}
    assert calls == [
        (
            ("atm", "members", "--json"),
            {"capture_output": True, "text": True, "timeout": 2.5},
        )
    ]


def test_wave_gates_fetch_once_and_pass_inherited_branch_base_and_target(monkeypatch):
    from hexide_git_gate import DispatchGateFacts

    calls = []
    monkeypatch.setattr(
        cron.git, "dispatch_gate_fetch", lambda *args, **kwargs: calls.append("fetch")
    )
    monkeypatch.setattr(
        cron.git, "dispatch_gate_worktrees", lambda *args, **kwargs: ("worktree",)
    )

    def facts(repo, branch, target, base, rows, **kwargs):
        calls.append((branch, target, base, rows))
        return DispatchGateFacts(True, True, (), True)

    monkeypatch.setattr(cron.git, "dispatch_gate_facts", facts)
    rows = [
        row("feature", stage="feature", branch="wave", base_commit="base"),
        row("dev", parent="feature", base_commit="base"),
    ]
    gates = cron.wave_gates(rows, CONFIG)
    assert calls.count("fetch") == 1
    assert calls[1:] == [("wave", "integrate/p", "base", ("worktree",))] * 2
    assert gates == {"feature": True, "dev": True}


def test_wave_gate_fetch_failure_holds_without_running_more_git(monkeypatch):
    from atm_bd_types import ErrorId, Refusal

    failure = Refusal(ErrorId.GIT_UNAVAILABLE, phase="p", reason="controlled failure")
    monkeypatch.setattr(
        cron.git, "dispatch_gate_fetch", lambda *args, **kwargs: failure
    )

    def unexpected(*args, **kwargs):
        pytest.fail("no downstream read after fetch failure")

    monkeypatch.setattr(cron.git, "dispatch_gate_worktrees", unexpected)
    monkeypatch.setattr(cron.git, "dispatch_gate_facts", unexpected)
    assert "controlled failure" in cron.wave_gates([row("dev")], CONFIG)["dev"]


def test_production_cron_uses_only_public_atm_bd_factories_and_obeys_budget():
    for name in (
        "phase_cron_impl.py",
        "hexide_cron_support.py",
        "hexide_cron_cache.py",
        "hexide_git_gate.py",
        "hexide_qa_roster.py",
    ):
        for node in ast.walk(ast.parse((SCRIPT.parent / name).read_text())):
            if isinstance(node, ast.FunctionDef):
                assert node.end_lineno - node.lineno + 1 <= 100, (name, node.name)
            if isinstance(node, ast.ImportFrom):
                if node.module == "atm_bd":
                    allowed = (
                        {"bead", "layer", "stack", "encode_evidence"}
                        if name == "hexide_assignment_store.py"
                        else {"bead", "layer", "stack", "refresh", "prepare_assignment"}
                        if name == "phase_cron_impl.py"
                        else set()
                    )
                    assert {a.name for a in node.names} <= allowed
                    assert all(a.asname is None for a in node.names)
                else:
                    assert node.module in {
                        "atm_bd.assignment",
                        "atm_bd.cron_execute",
                        "atm_bd.store.cache",
                    } or not (node.module or "").startswith("atm_bd.")
                assert not (node.module or "").startswith("atm_bd_types._")
            if isinstance(node, ast.Import):
                assert all(
                    a.name != "atm_bd"
                    and not a.name.startswith("atm_bd.")
                    and not a.name.startswith("atm_bd_types._")
                    for a in node.names
                )
            if isinstance(node, ast.Call) and (
                isinstance(node.func, ast.Name)
                and node.func.id in ("__import__", "import_module")
                or isinstance(node.func, ast.Attribute)
                and node.func.attr in ("__import__", "import_module")
            ):
                if (
                    node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                ):
                    assert node.args[0].value != "atm_bd" and not node.args[
                        0
                    ].value.startswith("atm_bd.")
                    assert not node.args[0].value.startswith("atm_bd_types._")


import yaml

DIAGRAM = yaml.safe_load((SCRIPT.parent / "diagrams/phase-cron.yaml").read_text())
TERMINAL_EDGES = [
    edge
    for node in DIAGRAM["decisions"]
    for edge in node["edges"]
    if edge["to"] in DIAGRAM["outcomes"] and not edge.get("adapter")
]


def edge_by_id(edge_id):
    return next(
        edge
        for node in DIAGRAM["decisions"]
        for edge in node["edges"]
        if edge["id"] == edge_id
    )


@pytest.mark.parametrize("edge", TERMINAL_EDGES, ids=lambda edge: edge["id"])
def test_terminal_dispatch_edges_match_the_cron_ssot(tmp_path, monkeypatch, edge):
    scenario = {**DIAGRAM["baseline"], **edge.get("given", {})}
    if scenario["caller"] == "missing":
        reply = cron.run({"phase": "p", "team": "t", "hook": "cron.tick"})
        assert reply["result"] == DIAGRAM["outcomes"][edge["to"]]["result"]
        assert "caller.identity" in reply["message"]
        return
    if scenario["phase"] in ("closed", "unreadable"):
        rows = [row("root", status="closed")] if scenario["phase"] == "closed" else []
        native, reads, reply = run(tmp_path, monkeypatch, rows)
        assert reply["result"] == DIAGRAM["outcomes"][edge["to"]]["result"]
        assert reply.get("atm-action", []) == []
        assert reads == [] and native.released
        if scenario["phase"] == "unreadable":
            assert reply["cron-output"][0]["kind"] == "error"
        return
    agent = "quality-mgr" if scenario["load"] == "uncapped" else "dev"
    if scenario["assignee"] == "unavailable":
        agent = "absent"
    candidate = row("work", stage=scenario["stage"], agent=agent)
    if scenario["metadata"] == "missing":
        candidate["bead"]["metadata"].pop("commands")
    tasks = []
    if scenario["task"] == "open":
        tasks.append({"task_id": "work", "assignee": agent, "state": "active"})
    if scenario["load"] == "2-or-more":
        tasks.extend(
            {"task_id": f"existing-{n}", "assignee": agent, "state": "active"}
            for n in range(2)
        )
    gates = {"work": True if scenario["gate"] == "pass" else "controlled hold"}
    land = {"state": scenario["ci"], "head": "current", "top_head": "current"}
    rows = [row("root", stage="phase", status=scenario["phase"]), candidate]
    actions, reports = cron.decide(
        rows,
        tasks,
        {"dev": "dev", "quality-mgr": "qa", "lead": "lead"},
        gates,
        CONFIG,
        TEMPLATES,
        land,
    )
    actual = "assign" if actions else "hold" if reports else "skip"
    assert actual == DIAGRAM["outcomes"][edge["to"]]["result"]
    if scenario["phase"] == "closed":
        assert actions == []


@pytest.mark.parametrize(
    "stage", ["qa", "quality-wave-review", "review", "land", "architect-triage"]
)
def test_assignment_template_map_and_render(stage, tmp_path):
    import shutil
    import subprocess
    import xml.etree.ElementTree as ET

    composer = shutil.which("sc-compose")
    if composer is None:
        pytest.skip("sc-compose is required to render assignment templates")
    references = SCRIPT.parent / "references"
    template = Path(cron.template_map()[stage])
    assert template == references / f"{stage}-assignment.xml.j2"
    vars_file = tmp_path / "vars.json"
    vars_file.write_text(
        json.dumps({"reviewers": ["req-qa", "arch-qa"], "report_bead": "findings"})
    )
    result = subprocess.run(
        [
            composer,
            "render",
            "--strict",
            "--file",
            str(template),
            "--var-file",
            str(vars_file),
            "--var",
            "task_id=scratch-1",
            "--var",
            "worktree_path=/wave",
            "--var",
            "base_commit=abc123",
            "--var",
            "phase_lead=lead",
            "--var",
            "mode=aggressive",
            "--var",
            "reduce=crate:10",
            "--var",
            "frozen_commit=frozen123",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    rendered = ET.fromstring(result.stdout)
    assert rendered.attrib["id"] == "scratch-1"
    if stage == "quality-wave-review":
        assert all(
            value in result.stdout
            for value in (
                "quality-mgr",
                "ceremony",
                "blastr",
                "lead",
                "req-qa",
                "frozen123",
                "findings",
            )
        )
    elif stage == "qa":
        assert "quality-mgr" in result.stdout
    elif stage == "review":
        assert all(
            value in result.stdout
            for value in ("aggressive", "crate:10", "hexide-bd-reviewer.md", "lead")
        )
    elif stage == "architect-triage":
        assert all(
            value in result.stdout
            for value in ("hexide-bd-architect.md", "frozen123", "N+1", "lead")
        )
    else:
        assert "wave-lifecycle.md" in result.stdout


def test_tick_selection_limits_actions_without_losing_deferred_fresh_work(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    assignments = [
        {"id": f"work-{n:02}", "to": "dev", "template": "dev.xml"} for n in range(40)
    ]
    selected, state = cron.select_attempts(assignments, "p")
    assert selected == assignments[:32]
    assert state[1] == set()
    state[0].acknowledge({item["id"] for item in selected})
    confirmed = assignments[32:]
    later, _ = cron.select_attempts(confirmed, "p")
    assert later == confirmed  # Work beyond the ATM bound is still eligible next pass.


def test_ready_fix_bead_dispatches_through_the_dev_assignment_template(
    tmp_path, monkeypatch
):
    templates = cron.template_map()
    actions, reports = cron.decide(
        [row("root", stage="phase"), row("fix", stage="fix")],
        [],
        {"dev": "dev"},
        {"fix": True},
        CONFIG,
        templates,
    )
    assert reports == []
    assert [(a["id"], a["to"], a["template"]) for a in actions] == [
        ("fix", "dev", templates["dev"])
    ]
    action = cron.action(actions[0], {"team": "t"}, CONFIG)
    assert action["command"] == "task.assign"
    assert (
        bytes(action["request"]["message_source"]["Template"]["raw_file_bytes"])
        == Path(templates["dev"]).read_bytes()
    )
    _, _, reply = run(
        tmp_path, monkeypatch, [row("root", stage="phase"), row("fix", stage="fix")]
    )
    assert reply["result"] == "handled"
    assert len(reply["atm-action"]) == 1
    request = reply["atm-action"][0]["request"]
    assert request["task_id"] == "fix" and request["to"]["agent"] == "dev"
    assert (
        bytes(request["message_source"]["Template"]["raw_file_bytes"])
        == Path(templates["dev"]).read_bytes()
    )


def test_review_inherits_reduce_from_phase_when_formula_value_is_empty():
    candidate = row(
        "review", stage="review", agent="reviewer", mode="aggressive", reduce=""
    )
    config = {**CONFIG, "reduce": ["core:20", "api:10"]}
    actions, reports = cron.decide(
        [row("root", stage="phase"), candidate],
        [],
        {"reviewer": "qa"},
        {"review": True},
        config,
        cron.template_map(),
    )
    assert reports == []
    assert actions[0]["vars"]["reduce"] == ["core:20", "api:10"]
    assert actions[0]["vars"]["mode"] == "aggressive"


@pytest.mark.parametrize("completed", ["review", "qa", "both"])
def test_formula_children_inherit_wave_metadata_and_triage_waits(
    tmp_path, monkeypatch, completed
):
    install_quality_fixture(tmp_path)
    monkeypatch.chdir(tmp_path)
    wave_metadata = {
        "phase": "p",
        "branch": "wave",
        "worktree": "/wave",
        "module": "whole-wave",
        "paths": ["src"],
        "commands": "test",
        "base_commit": "base",
    }

    def view(bid, labels, assignee, metadata, parent=None, blocked=()):
        return {
            "bead": {
                "id": bid,
                "title": bid,
                "status": "open",
                "priority": 2,
                "labels": labels,
                "assignee": assignee,
                "metadata": metadata,
                "dependencies": (
                    [{"type": "parent-child", "depends_on_id": parent}]
                    if parent
                    else []
                ),
            },
            "blocked": list(blocked),
        }

    common = {
        "base_commit": "base",
        "frozen_commit": "frozen",
        "report_bead": "findings",
    }
    steps = [
        {
            "id": "hexide_wave_review",
            "labels": ["stage:review"],
            "assignee": "reviewer",
            "metadata": {**common, "mode": "aggressive", "reduce": "core:20"},
        },
        {
            "id": "quality_wave_review",
            "labels": ["stage:qa"],
            "assignee": "quality-mgr",
            "metadata": {
                **common,
                "wave_end_role": "quality-wave-review",
                "wave": "1",
                "mode": "aggressive",
            },
        },
        {
            "id": "hexide_wave_triage",
            "labels": ["stage:review"],
            "assignee": "architect",
            "metadata": {**common, "wave_end_role": "triage"},
            "needs": ["hexide_wave_review", "quality_wave_review"],
        },
    ]
    root = view("root", ["stage:phase"], None, {})
    wave = view("wave", ["stage:other"], None, wave_metadata, parent="root")
    arm = view("arm", ["stage:other"], None, {}, parent="wave")
    children = [
        view(
            step["id"],
            step["labels"],
            step["assignee"],
            step["metadata"],
            parent="arm",
            blocked=step.get("needs", []),
        )
        for step in steps
    ]
    rows = [root, wave, arm, *children]
    roles = {"reviewer": "qa", "quality-mgr": "qa", "architect": "architect"}
    from types import SimpleNamespace

    seen_branches = []
    monkeypatch.setattr(cron.git, "dispatch_gate_fetch", lambda *args, **kwargs: None)
    monkeypatch.setattr(cron.git, "dispatch_gate_worktrees", lambda *args, **kwargs: [])

    def facts(repo, branch, target, base, worktrees, **kwargs):
        seen_branches.append((branch, base))
        return SimpleNamespace(blocked_reason=lambda target: None)

    monkeypatch.setattr(cron.git, "dispatch_gate_facts", facts)
    gates = cron.wave_gates(rows, CONFIG)
    assert seen_branches.count(("wave", "base")) >= 3
    templates = cron.template_map()
    actions, reports = cron.decide(rows, [], roles, gates, CONFIG, templates)
    assert reports == []
    assert {item["id"] for item in actions} == {
        "hexide_wave_review",
        "quality_wave_review",
    }
    review = next(item for item in actions if item["id"] == "hexide_wave_review")
    assert (
        review["vars"]["mode"] == "aggressive" and review["vars"]["reduce"] == "core:20"
    )
    assert (
        review["vars"]["report_bead"] == "findings"
        and review["vars"]["worktree_path"] == "/wave"
    )
    for item, role in zip(children[:2], ("review", "qa")):
        if completed in (role, "both"):
            item["bead"]["status"] = "closed"
    children[2]["blocked"] = [
        item["bead"]["id"]
        for item in children[:2]
        if item["bead"]["status"] != "closed"
    ]
    actions, reports = cron.decide(rows, [], roles, gates, CONFIG, templates)
    assert reports == []
    if completed == "both":
        assert [(item["id"], item["template"]) for item in actions] == [
            ("hexide_wave_triage", templates["architect-triage"])
        ]
    else:
        assert {item["id"] for item in actions} == set(children[2]["blocked"])
        assert all(item["id"] != "hexide_wave_triage" for item in actions)


def test_wave_end_triage_uses_architect_template():
    templates = cron.template_map()
    candidate = row(
        "triage",
        stage="review",
        agent="architect",
        wave_end_role="triage",
        frozen_commit="frozen",
    )
    actions, reports = cron.decide(
        [row("root", stage="phase"), candidate],
        [],
        {"architect": "architect"},
        {"triage": True},
        CONFIG,
        templates,
    )
    assert reports == []
    assert actions[0]["template"] == templates["architect-triage"]
    assert actions[0]["vars"]["frozen_commit"] == "frozen"


def test_dispatch_has_no_unsourced_per_tick_assignment_limit():
    rows = [row(f"work-{n:02d}", agent=f"dev-{n}") for n in range(40)]
    actions, reports = decide(rows, roles={f"dev-{n}": "dev" for n in range(40)})
    assert reports == []
    assert [a["id"] for a in actions] == [f"work-{n:02d}" for n in range(40)]


@pytest.mark.parametrize("stage", ["qa", "review"])
def test_ready_review_work_assigns_pour_reviewer_through_the_copied_template(
    tmp_path, monkeypatch, stage
):
    reviewer = "pour-named-reviewer"
    bead_id = f"ready-{stage}"
    native, reads, reply = run(
        tmp_path,
        monkeypatch,
        [
            row("root", stage="phase"),
            row(bead_id, stage=stage, agent=reviewer, parent="root"),
        ],
        members=[{"name": reviewer, "agent_type": "qa"}],
    )
    assert reply["result"] == "handled" and "cron-output" not in reply
    assert native.calls == ["p", "p"] and native.closed == [] and native.released
    assert reads == [
        ("atm", "task", "list", "--all", "--team", "t", "--json"),
        ("atm", "members", "--team", "t", "--json"),
    ]
    [action] = reply["atm-action"]
    template = SCRIPT.parent / "references" / f"{stage}-assignment.xml.j2"
    assert Path(cron.template_map()[stage]) == template
    assert action["command"] == "task.assign" and action["as"] == "lead"
    request = action["request"]
    assert request["task_id"] == bead_id
    assert request["to"] == {"agent": reviewer}
    source = request["message_source"]["Template"]
    assert source["canonical_template_path"] == str(template.resolve())
    assert bytes(source["raw_file_bytes"]) == template.read_bytes()
    frontmatter = yaml.safe_load(template.read_text().split("---", 2)[1])
    values = source["var_file_values"]
    expected = {
        "task_id": bead_id,
        "worktree_path": "/wave",
        "base_commit": "base",
        "phase_lead": "lead",
    }
    if stage == "review":
        expected.update(mode="normal", reduce=[])
    elif stage == "qa" and "reviewers" in values:
        expected = {
            "task_id": bead_id,
            "worktree_path": "/wave",
            "base_commit": "base",
            "frozen_commit": "frozen",
            "report_bead": "findings",
            "reviewers": [],
            "phase_lead": "lead",
        }
    assert {
        name: values[name] for name in frontmatter["required_variables"]
    } == expected


@pytest.mark.parametrize(
    ("base", "found", "expected"),
    [
        (
            "a" * 40,
            {"a" * 40 + "^{commit}"},
            ["origin/" + "a" * 40 + "^{commit}", "a" * 40 + "^{commit}"],
        ),
        (
            "wave-base",
            {"origin/wave-base^{commit}"},
            ["origin/wave-base^{commit}"],
        ),
        ("b" * 40, set(), ["origin/" + "b" * 40 + "^{commit}", "b" * 40 + "^{commit}"]),
    ],
)
def test_merge_gate_resolves_commit_and_remote_branch_base(
    tmp_path, base, found, expected
):
    import subprocess

    calls = []

    def git(args, **kwargs):
        calls.append(args)
        if args[1] == "rev-parse":
            return subprocess.CompletedProcess(
                args, 0 if args[-1] in found else 1, "", ""
            )
        assert args[1] == "merge-tree"
        return subprocess.CompletedProcess(args, 0, "", "")

    result = cron.git.dispatch_gate_merge_tree(
        tmp_path, "wave", "integrate", base, phase="p", run=git
    )
    assert [args[-1] for args in calls if args[1] == "rev-parse"] == expected
    assert result.base_branch_exists == bool(found)
    assert any(args[1] == "merge-tree" for args in calls) == bool(found)


def test_cron_binds_authenticated_caller_and_restores_previous_identity(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("ATM_IDENTITY", "previous")
    native, reads, reply = run(
        tmp_path, monkeypatch, [row("root", stage="phase"), row("dev")]
    )
    assert reply["result"] == "handled" and reads
    assert os.environ["ATM_IDENTITY"] == "previous"


@pytest.mark.parametrize("top_level", [None, "integration/real"])
def test_tick_uses_only_top_level_integration_branch(tmp_path, monkeypatch, top_level):
    monkeypatch.chdir(tmp_path)
    phase = tmp_path / ".atm-bd/phase-p.toml"
    phase.parent.mkdir()
    top = f'integration_branch = "{top_level}"\n' if top_level else ""
    phase.write_text(
        'phase-lead = "lead"\n'
        + top
        + '[plugin]\nroot = "root"\nintegration_branch = "wrong/plugin"\n'
    )
    native = NativeCache([row("root", stage="phase"), row("dev")])
    from hexide_cron_cache import Cache

    seen = []

    def read(*argv):
        if argv[1] == "task":
            return []
        return {"members": [{"name": "dev", "agent_type": "dev"}]}

    def gates(rows, config):
        seen.append(config["integration_branch"])
        return {"dev": True}

    result = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
        read,
        gates,
    )
    assert result["result"] == "handled"
    assert seen == [top_level or ""]


@pytest.mark.parametrize("target", ["", "   "])
def test_dispatch_gate_holds_without_integration_branch(tmp_path, target):
    import subprocess
    from atm_bd_types import Refusal

    calls = []

    def git(args, **kwargs):
        calls.append(args)
        assert args[1] == "rev-parse"
        return subprocess.CompletedProcess(args, 0, "", "")

    rows = [
        cron.git.DispatchGateWorktree(path=str(tmp_path), branch="wave", head="abc")
    ]
    result = cron.git.dispatch_gate_facts(
        tmp_path, "wave", target, "a" * 40, rows, phase="p", run=git
    )
    assert isinstance(result, Refusal)
    assert "integration_branch target is missing" in result.message()
    assert "Set the top-level integration_branch" in result.message()
    assert all(args[1] != "merge-tree" for args in calls)


@pytest.mark.parametrize("stdout", ["", "deadbeef\x00\x00"])
def test_merge_tree_exit_one_without_files_is_an_error(tmp_path, stdout):
    import subprocess
    from atm_bd_types import Refusal

    def git(args, **kwargs):
        if args[1] == "rev-parse":
            return subprocess.CompletedProcess(args, 0, "", "")
        return subprocess.CompletedProcess(
            args, 1, stdout, "merge-tree: origin/ - not something we can merge"
        )

    result = cron.git.dispatch_gate_merge_tree(
        tmp_path, "wave", "integration", "a" * 40, phase="p", run=git
    )
    assert isinstance(result, Refusal)
    assert "without listing files" in result.message()


def test_merge_gate_rejects_local_only_branch(tmp_path):
    import subprocess

    calls = []

    def git(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 1, "", "")

    result = cron.git.dispatch_gate_merge_tree(
        tmp_path, "wave", "integrate", "local-only", phase="p", run=git
    )
    assert result.base_branch_exists is False
    assert [args[-1] for args in calls] == ["origin/local-only^{commit}"]
    facts = cron.git.DispatchGateFacts(True, True, (), result.base_branch_exists)
    assert facts.blocked_reason("integrate") == "base missing (branch or commit)"


@pytest.mark.parametrize(
    "check, expected",
    [
        ("SUCCESS", "passing"),
        ("PENDING", "pending"),
        ("FAILURE", "failing"),
        ("", "pending"),
    ],
)
def test_land_facts_read_last_ledger_layer_and_matching_checks(check, expected):
    from types import SimpleNamespace

    first, last = "a" * 40, "b" * 40
    ledger = row(
        "stack",
        stage="stack",
        trunk="integrate/p",
        layers=[
            {"branch": "wave/1", "head": first, "pr": 7, "base": "integrate/p"},
            {"branch": "wave/2", "head": last, "pr": 8, "base": "wave/1"},
        ],
    )
    calls = []

    def runner(args, **kwargs):
        calls.append(args)
        return SimpleNamespace(
            returncode=0,
            stderr="",
            stdout=json.dumps([check]) if "statusCheckRollup" in args else last,
        )

    facts = cron.land_facts([ledger], CONFIG, runner)
    assert facts["state"] == expected
    assert facts["top_head"] == last
    assert facts["pr_number"] == 8
    assert all(args[:4] == ["gh", "pr", "view", "8"] for args in calls)
    actions, _ = decide([row("land", stage="land", agent="other")], land=facts)
    assert [a["to"] for a in actions] == (["lead"] if expected == "passing" else [])


def test_land_facts_refuse_missing_duplicate_or_moving_ledger():
    from types import SimpleNamespace

    head = "a" * 40
    ledger = row(
        "stack",
        stage="stack",
        layers=[{"branch": "wave/1", "head": head, "pr": 1, "base": "main"}],
    )
    assert cron.land_facts([], CONFIG) == {}
    assert cron.land_facts([ledger, ledger], CONFIG) == {}
    assert cron.land_facts([ledger], {**CONFIG, "integration_branch": ""}) == {}
    responses = iter([head, '["SUCCESS"]', "b" * 40])

    def runner(*args, **kwargs):
        return SimpleNamespace(returncode=0, stderr="", stdout=next(responses))

    assert cron.land_facts([ledger], CONFIG, runner) == {}


def test_stack_bead_is_not_assigned():
    actions, reports = decide([row("ledger", stage="stack", agent="dev")])
    assert actions == []
    assert reports == []


def test_tick_supplies_collected_land_facts_to_assignment(tmp_path, monkeypatch):
    observed = []
    facts = {"state": "passing", "head": "head", "top_head": "head", "pr_number": 8}

    def collect(rows, config):
        observed.append([view["bead"]["id"] for view in rows])
        return facts

    monkeypatch.setattr(cron, "land_facts", collect)
    _, _, reply = run(
        tmp_path,
        monkeypatch,
        [row("root", stage="phase"), row("land", stage="land", agent="other")],
        members=[{"name": "lead", "agent_type": "lead"}],
    )
    assert observed == [["root", "land"]]
    assert reply["result"] == "handled"
    assert reply["atm-action"][0]["as"] == "lead"
    assert reply["atm-action"][0]["request"]["to"]["agent"] == "lead"


@pytest.mark.parametrize("hook", ["cron.tick", "cron.stop"])
def test_deferred_sync_never_decides_or_acknowledges(tmp_path, monkeypatch, hook):
    from hexide_cron_cache import Cache

    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    native = NativeCache(
        [row("root", stage="phase"), row("work"), row("land", stage="land")]
    )
    native.sync = lambda phase, timeout: {"deferred": True}
    native.unannounced_escalations = lambda: [{"phase": "p", "bead": "x", "seq": 3}]
    native.mark_announced = lambda seq: pytest.fail(
        "deferred tick acknowledged escalation"
    )
    monkeypatch.setattr(
        cron, "land_facts", lambda *args: pytest.fail("deferred tick read LAND facts")
    )

    def unexpected(*args, **kwargs):
        pytest.fail("deferred tick made a decision or read ATM")

    reply = cron.run(
        {"phase": "p", "team": "t", "hook": hook, "caller": {"identity": "lead"}},
        lambda _: Cache("p", native),
        unexpected,
        unexpected,
    )
    assert native.calls == [] and native.closed == [] and native.released
    if hook == "cron.stop":
        assert reply == {"stop": False}
    else:
        assert reply == {
            "result": "pass-through",
            "cron-output": [
                {
                    "kind": "message",
                    "body": "cache sync deferred after 4s; no decisions this tick; next tick retries",
                }
            ],
        }


def test_refresh_refuses_snapshot_with_missing_ready_base(tmp_path, monkeypatch):
    from hexide_cron_cache import Cache

    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    blocked = row("work")
    blocked["blocked"] = None
    native = NativeCache([row("root", stage="phase"), blocked])

    def unexpected(*args, **kwargs):
        pytest.fail("incomplete ready base was used for a decision")

    reply = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
        unexpected,
        unexpected,
    )
    assert reply["result"] == "pass-through"
    assert "sync deferred" in reply["cron-output"][0]["body"]
    assert native.closed == [] and native.released


def test_refresh_outage_reports_cache_unavailable(tmp_path, monkeypatch):
    from hexide_cron_cache import Cache

    monkeypatch.chdir(tmp_path)
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / ".atm-bd/phase-p.toml").write_text(
        'root = "root"\nphase-lead = "lead"\n'
    )
    native = NativeCache([row("root", stage="phase")])
    native.sync = lambda phase, timeout: {"outage": {"last_error": "controlled outage"}}
    reply = cron.run(
        {
            "phase": "p",
            "team": "t",
            "hook": "cron.tick",
            "caller": {"identity": "lead"},
        },
        lambda _: Cache("p", native),
    )
    assert reply["result"] == "pass-through"
    assert "CACHE_UNAVAILABLE" in reply["cron-output"][0]["body"]
    assert native.calls == [] and native.released
