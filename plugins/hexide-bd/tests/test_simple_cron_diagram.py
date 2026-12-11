"""Drive each cron diagram edge with a controlled cache and ATM roster."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from atm_bd_types import Stage, Status

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("simple_cron", ROOT / "simple_cron.py")
cron = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cron)
from hexide_cron_cache import CachedBead

DIAGRAM = yaml.safe_load((ROOT / "diagrams/cron.yaml").read_text())
EDGES = [edge for node in DIAGRAM["decisions"] for edge in node["edges"]]


def row(
    id,
    status=Status.OPEN,
    parent=None,
    blockers=(),
    assignee="dev",
    template="references/dev-assignment.xml.j2",
    issue_type="task",
):
    return CachedBead(
        id,
        id,
        status,
        1,
        Stage.DEV,
        assignee,
        None,
        parent,
        None,
        blockers,
        template,
        issue_type,
    )


class FakeCache:
    def __init__(self, rows, fail=False):
        self.rows, self.fail, self.closes = rows, fail, []

    def list(self):
        if self.fail:
            raise RuntimeError("controlled read failure")
        return self.rows

    def close(self, bead):
        self.closes.append(bead.id)

    def close_handle(self):
        pass


@pytest.mark.parametrize("edge", EDGES, ids=lambda edge: edge["id"])
def test_diagram_edges_match_cron(edge):
    scenario = {**DIAGRAM["baseline"], **edge.get("given", {})}
    work = row(
        "work", blockers=("blocker",) if scenario["ready"] == "not-ready" else ()
    )
    rows = [work]
    parent = scenario["parent"]
    if parent != "no-child":
        rows += [
            row(
                "parent",
                Status.IN_PROGRESS,
                blockers=("blocker",) if parent == "blocked" else (),
                assignee=None,
                issue_type="bug" if parent == "not-closable" else "epic",
            ),
            row(
                "child",
                Status.OPEN if parent == "open-child" else Status.CLOSED,
                "parent",
                assignee=None,
            ),
        ]
    tasks = (
        [
            {"task_id": f"existing-{n}", "assignee": "dev", "state": "active"}
            for n in range(2)
        ]
        if scenario["load"] == "at-cap"
        else []
    )
    cache = FakeCache(
        [] if scenario["phase"] == "other" else rows,
        fail=scenario["cache"] == "read-fails",
    )

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]}
            if args[1] == "members"
            else tasks
        )

    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        lambda _: cache,
        read,
    )
    assignments = [a["request"]["task_id"] for a in reply.get("atm-action", [])]
    if edge["id"] in ("cache.fails", "phase.other"):
        assert reply == {"result": "pass-through"} and not cache.closes
    elif edge["id"] == "parent.empty":
        assert cache.closes == ["parent"]
    elif edge["id"] in ("parent.blocked", "parent.busy", "parent.not-closable"):
        assert not cache.closes
    elif edge["id"] in ("ready.no", "load.cap"):
        assert "work" not in assignments
    else:
        assert "work" in assignments


@pytest.mark.parametrize("maximum", [1, 3])
def test_cap_uses_roster_maximum(maximum):
    cache = FakeCache([row(f"work-{i}") for i in range(8)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {"max_tasks": maximum}}]}
            if args[1] == "members"
            else []
        )

    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        lambda _: cache,
        read,
    )
    assert len(reply["atm-action"]) == 2 * maximum


def test_scratch_phase_completes_in_controlled_ticks():
    from dataclasses import replace

    rows = [
        row("sprint", Status.IN_PROGRESS, assignee=None, issue_type="epic"),
        *[row(f"work-{i}", parent="sprint") for i in range(3)],
    ]
    cache = FakeCache(rows)
    completed = []

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {"max_tasks": 1}}]}
            if args[1] == "members"
            else []
        )

    envelope = {"phase": "p", "team": "t", "caller": {"identity": "lead"}}
    for _ in range(4):
        reply = cron.run(envelope, lambda _: cache, read)
        ids = [a["request"]["task_id"] for a in reply.get("atm-action", [])]
        completed.extend(ids)
        cache.rows = [
            replace(b, status=Status.CLOSED) if b.id in ids else b for b in cache.rows
        ]
        if "sprint" in cache.closes:
            break
    assert completed == ["work-0", "work-1", "work-2"]
    assert cache.closes == ["sprint"]


def test_qa_roster_max_three_allows_six_assignments():
    cache = FakeCache([row(f"qa-{i}", assignee="qa") for i in range(8)])

    def read(*args):
        if args[1] == "members":
            return {"members": [{"name": "qa", "extra": {"max_tasks": 3}}]}
        return []

    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        lambda _: cache,
        read,
    )
    assert len(reply["atm-action"]) == 6
    assert all(a["request"]["to"]["agent"] == "qa" for a in reply["atm-action"])


def test_cron_assigns_through_pour_template(tmp_path):
    from hexide_cron_cache import Cache

    metadata = {
        "template": "references/dev-assignment.xml.j2",
        "worktree_path": "/wave",
        "base_commit": "abc",
        "module": "m",
        "paths": "src",
        "commands": "test",
        "phase_lead": "lead",
        "retry_limit": "1",
    }

    class Native:
        def list(self, phase):
            assert phase == "p"
            bead = {"id": "work", "status": "open", "priority": 1, "assignee": "dev"}
            bead.update(labels=["stage:dev"], metadata=metadata)
            return {"rows": [{"bead": bead, "blocked": []}]}

    fake = FakeCache(Cache("p", Native()).list())

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    result = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        lambda _: fake,
        read,
    )
    source = result["atm-action"][0]["request"]["message_source"]["Template"]
    template = Path(source["canonical_template_path"])
    assert template == ROOT / "assets" / metadata["template"]
    assert bytes(source["raw_file_bytes"]) == template.read_bytes()
    values = source["explicit_values"]
    assert values["assigned_by"] == "hexide-bd-lite.cron"
    assert values["task_id"] == "work"
    var_file = tmp_path / "vars.json"
    var_file.write_text(json.dumps(values))
    check = ["sc-compose", "validate", "--file", str(template), "--var-file"]
    check += [str(var_file), "--check-render", "--strict"]
    assert subprocess.run(check, capture_output=True).returncode == 0


def test_cron_never_sends_description_as_prompt():
    from hexide_cron_cache import Cache

    class Native:
        def list(self, phase):
            assert phase == "p"
            return {
                "rows": [
                    {
                        "bead": {
                            "id": "work",
                            "status": "open",
                            "priority": 1,
                            "assignee": "dev",
                            "description": "Implement the requested change",
                            "labels": ["stage:dev"],
                            "metadata": {},
                        },
                        "blocked": [],
                    }
                ]
            }

    cached = Cache("p", Native()).list()
    assert cached[0].template is None
    assert cached[0].description == "Implement the requested change"
    fake = FakeCache(cached)

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    result = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        lambda _: fake,
        read,
    )
    assert result == {"result": "pass-through"}


# ATM cron.stop contract (atm docs cron.md, fixture reply.stop-false): the reply
# must carry a boolean "stop"; anything else is HOOK.MALFORMED and no tick runs.
def test_cron_stop_reply_is_boolean_stop():
    out = subprocess.run(
        [sys.executable, str(ROOT / "simple_cron.py")],
        input=json.dumps({"hook": "cron.stop"}),
        capture_output=True,
        text=True,
    )
    assert json.loads(out.stdout) == {"stop": False}


@pytest.mark.parametrize(
    "hook,reply",
    [("cron.stop", {"stop": False}), ("cron.tick", {"result": "pass-through"})],
)
def test_cron_script_fallback_reply_shape(tmp_path, hook, reply):
    script = ROOT / "skills/hexide-bd-lite/scripts/cron.py"
    out = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        input=json.dumps({"hook": hook}),
        capture_output=True,
        text=True,
    )
    assert json.loads(out.stdout) == reply
