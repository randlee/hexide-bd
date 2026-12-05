"""Controlled scratch-phase integration; no timer or live ATM daemon is used.

Run: <wheel-venv>/bin/python -m pytest -q plugins/hexide-bd/tests/test_scratch_phase.py
Install local atm-bd and Hexide wheels plus pytest in wheel-venv first.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

cli = pytest.importorskip(
    "atm_bd.cli", reason="install a local atm-bd wheel to run the scratch test"
)
pytest.importorskip(
    "hexide_bd", reason="install the Hexide wheel to run the scratch test"
)
from hexide_bd import phase_cron_impl as phase_cron
from hexide_bd import task_close_hook_impl as task_close_hook
from hexide_bd.hexide_cron_cache import Cache

from scratch_atm import install_stub_atm


def bead(name, stage, *, assignee=None, blockers=(), status="open"):
    return {
        "bead": {
            "id": name,
            "status": status,
            "priority": 2,
            "labels": [f"stage:{stage}"],
            "assignee": assignee,
            "metadata": {
                "phase": "scratch",
                "worktree": "/wave",
                "module": "example",
                "paths": ["src"],
                "commands": "test",
                "base_commit": "abc",
            },
            "dependencies": [],
        },
        "blocked": list(blockers),
    }


class ScratchCache:
    """Adapted from abd-ye4's in-memory ScratchPhase; ticks read a snapshot."""

    def __init__(self, rows):
        self.rows = rows

    def list(self, phase):
        assert phase == "scratch"
        return {"rows": self.rows}

    def write(self, *args):
        raise AssertionError(f"unexpected parent closure: {args}")

    def close(self):
        pass


def test_controlled_install_start_tick_close_review_hold_and_stop(
    tmp_path, monkeypatch
):
    repo = tmp_path / "repo"
    repo.mkdir()
    bindir = install_stub_atm(tmp_path / "bin")
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.chdir(repo)
    bd = bindir / "bd"
    bd.write_text(f"#!{sys.executable}\nimport json\nprint(json.dumps([]))\n")
    bd.chmod(0o755)
    monkeypatch.setitem(
        sys.modules, "bd_cache_rs", SimpleNamespace(__version__="0.2.0")
    )
    assert cli.main(["install", "hexide-bd-lite", "--repo", str(repo)]) == 0
    assert (repo / ".claude/skills/hexide-bd/SKILL.md").is_file()
    assert (repo / ".claude/agents/hexide-bd-reviewer.md").is_file()
    (repo / ".atm-bd/phase-scratch.toml").write_text("""
phase = "scratch"
team = "scratch-team"
phase-lead = "lead"
integration_branch = "integration/scratch"
[[hooks]]
name = "task.close"
module = "hexide_bd.task_close_hook"
timeout_ms = 2500
[[cron]]
name = "hexide-dispatch"
expression = "*/30 * * * * *"
module = "hexide_bd.phase_cron"
stop = "atm cron end --phase scratch"
[plugin]
profile = "hexide_bd:PhaseProfile"
root = "root"
""")
    # This controlled plan has a dev bead and the mandatory wave review bead.
    rows = [
        bead("root", "phase"),
        bead("dev-1", "dev", assignee="dev"),
        bead("review-1", "review", assignee="reviewer", blockers=["dev-1"]),
    ]
    assert cli.main(["start", "--phase", "scratch"]) == 0
    statefile = bindir / "atm-state.json"
    state = json.loads(statefile.read_text())
    assert [state[k][0]["active"] for k in ("hook", "cron")] == [True, True]
    native = ScratchCache(rows)

    def cache_factory(_):
        return Cache("scratch", native)

    def read(*args):
        if args[1] == "task":
            return []
        return {
            "members": [
                {"name": "dev", "agent_type": "dev"},
                {"name": "reviewer", "agent_type": "qa"},
            ]
        }

    def tick():
        return phase_cron.run(
            {
                "phase": "scratch",
                "team": "scratch-team",
                "hook": "cron.tick",
                "caller": {"identity": "lead"},
            },
            cache_factory,
            read,
            lambda _rows, _config: {"dev-1": True, "review-1": True},
        )

    try:
        result = tick()
        assert "atm-action" in result, result
        assert [a["request"]["task_id"] for a in result["atm-action"]] == ["dev-1"]
        rows[1]["bead"]["status"] = "closed"
        close_input = {
            "schema_version": "1.0.0",
            "hook": "task.close",
            "team": "scratch-team",
            "phase": "scratch",
            "caller": {"identity": "dev", "team": "scratch-team", "host": None},
            "custom": {},
            "request": {
                "home_dir": str(tmp_path),
                "current_dir": str(repo),
                "caller_identity": "dev",
                "caller_team": "scratch-team",
                "to": None,
                "message_source": {
                    "Inline": '```json\n{"not_reproducible":"controlled scratch"}\n```'
                },
                "requires_ack": False,
                "task_id": "dev-1",
                "task_op": {"op": "close", "outcome": "completed"},
                "dry_run": False,
            },
        }

        def runner(args, **kwargs):
            if args[0] == "bd":
                output = json.dumps([rows[1]["bead"]])
            else:
                output = json.dumps({"count": 0})
            return subprocess.CompletedProcess(args, 0, output, "")

        closed = json.loads(task_close_hook.run(json.dumps(close_input), repo, runner))
        assert closed["result"] == "handled"
        assert [a["command"] for a in closed["atm-action"]] == [
            "task.close",
            "cron.trigger",
        ]
        rows[2]["blocked"] = []
        review = tick()
        assert [a["request"]["task_id"] for a in review["atm-action"]] == ["review-1"]
    finally:
        assert cli.main(["stop", "--phase", "scratch"]) == 0
    state = json.loads(statefile.read_text())
    assert [state[k][0]["active"] for k in ("hook", "cron")] == [False, False]


@pytest.mark.skip(
    reason="pending: QA/review completion and LAND execution in the scratch phase"
)
def test_review_completion_and_land_execution_are_pending():
    pass


@pytest.mark.skip(
    reason="pending: real ATM 1.7.1 and deterministic tick completion seam"
)
def test_real_atm_171_tick_dispatch_is_pending():
    pass
