"""Doctor requests have controlled inputs and never invoke external commands."""

import io
import json
import os
from pathlib import Path
import runpy
import subprocess

import pytest

from test_hexide_close_dispatch import close
from test_simple_cron_diagram import cron
from test_hook_strategy import HOOKS
from test_task_start_hook import hook as start

ROOT = Path(__file__).parents[1]


@pytest.mark.parametrize("name", ["task.assign", "task.start", "task.close", "cron"])
def test_doctor_answers_without_identity_or_profile_work(name, monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        pytest.fail("doctor performed profile or external work")

    monkeypatch.delenv("ATM_IDENTITY", raising=False)
    monkeypatch.delenv("BEADS_ACTOR", raising=False)
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(os, "execv", forbidden)
    request = {"hook": "doctor"}
    if name == "cron":
        reply = cron.run(request)
    else:
        from atm_bd.route_hook import worker

        reply = json.loads(worker(json.dumps(request)))
    assert reply == {"success": True, "message": "ok", "findings": []}


@pytest.mark.parametrize("name", ["task.assign", "task.start", "task.close", "cron"])
def test_doctor_reports_missing_bootstrap_as_failure(
    name, monkeypatch, tmp_path, capsys
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.stdin", io.StringIO('{"hook":"doctor"}'))
    if name == "cron":
        runpy.run_path(str(ROOT / "skills/hexide-bd-lite/scripts/cron.py"))
    else:
        from atm_bd.route_hook import main

        monkeypatch.setattr("sys.argv", ["route_hook.py"])
        main()
    out, err = capsys.readouterr()
    reply = json.loads(out)
    assert set(reply) == {"success", "message", "findings"}
    assert reply["success"] is False and reply["findings"] == []
    assert "atm-bd install" in reply["message"]
    assert ("PHASE_CONFIG_INVALID" in err) == (name == "cron")
