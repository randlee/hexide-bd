"""Controlled checks for cron's shared deadline and selected profile."""

import ast
import importlib.util
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "plugins/hexide-bd"
spec = importlib.util.spec_from_file_location(
    "deadline_profile",
    PACKAGE / "__init__.py",
    submodule_search_locations=[str(PACKAGE)],
)
package = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = package
spec.loader.exec_module(package)
from deadline_profile import simple_cron as cron
from deadline_profile import hexide_worktree as worktree


def test_tick_budget_is_inside_launcher_timeout():
    tree = ast.parse((PACKAGE / "skills/hexide-bd-lite/scripts/cron.py").read_text())
    values = {
        node.targets[0].id: node.value.value
        for node in tree.body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
    }
    assert values["CRON_TIMEOUT_MS"] - cron.BUDGET_S * 1000 == 2000


def test_shared_deadline_reaches_assignment_and_worktree(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(worktree.time, "monotonic", lambda: 90)
    monkeypatch.setattr(
        cron,
        "worktree_for",
        lambda branch, repo, *, deadline: (
            seen.update(branch=branch, repo=repo, worktree_deadline=deadline) or "/work"
        ),
    )

    class FakeBd:
        def __init__(self, repo, *, deadline):
            seen.update(repo=repo, bd_deadline=deadline)

        def ready(self, phase):
            seen["phase"] = phase
            return ["ready"]

    def assign(envelope, ready, templates, audit, *, extra_values, deadline):
        seen.update(
            audit=audit,
            assign_deadline=deadline,
            values=extra_values({"metadata": {"branch": "wave"}}),
        )
        return [], []

    monkeypatch.setattr(cron, "Bd", FakeBd)
    monkeypatch.setattr(cron.cron_collect, "assign_actions", assign)
    cron.plan_assignments({}, tmp_path, "p", 100, "hexide-bd-swarm")
    assert seen == {
        "repo": tmp_path,
        "bd_deadline": 100,
        "phase": "p",
        "audit": "hexide-bd-swarm.cron",
        "assign_deadline": 100,
        "branch": "wave",
        "worktree_deadline": 100,
        "values": {"templates": str(cron.REFERENCES), "worktree_path": "/work"},
    }


def test_worktree_runner_uses_remaining_time(monkeypatch):
    monkeypatch.setattr(worktree.time, "monotonic", lambda: 90)
    calls = []

    def runner(args, **kwargs):
        calls.append(kwargs)
        return SimpleNamespace(stdout="worktree /wave\nbranch refs/heads/wave\n")

    assert worktree.worktree_for("wave", runner=runner, deadline=100) == "/wave"
    assert calls[0]["timeout"] == 10
    with pytest.raises(subprocess.TimeoutExpired):
        worktree.worktree_for("wave", runner=runner, deadline=90)
    assert len(calls) == 1


def test_swarm_tick_closes_its_own_profile(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(cron, "files", lambda name: tmp_path / name)
    monkeypatch.setattr(cron.time, "monotonic", lambda: 10)
    monkeypatch.setattr(
        cron.cron_collect,
        "close_parents",
        lambda phase, root, *, deadline: seen.update(root=root, deadline=deadline),
    )
    monkeypatch.setattr(
        cron,
        "plan_assignments",
        lambda envelope, repo, phase, deadline, profile, values: ([], []),
    )
    assert cron.run({"phase": "p"}, profile="hexide-bd-swarm") == {
        "result": "pass-through"
    }
    assert seen == {"root": tmp_path / "hexide_bd_swarm/assets", "deadline": 38}
