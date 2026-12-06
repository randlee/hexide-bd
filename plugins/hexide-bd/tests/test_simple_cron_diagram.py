"""Drive each cron diagram edge with a controlled cache and ATM roster."""

import importlib.util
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


def row(id, status=Status.OPEN, parent=None, blockers=(), assignee="dev"):
    return CachedBead(
        id, id, status, 1, Stage.DEV, assignee, None, parent, None, blockers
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
    elif edge["id"] in ("parent.blocked", "parent.busy"):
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
        row("sprint", Status.IN_PROGRESS),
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
