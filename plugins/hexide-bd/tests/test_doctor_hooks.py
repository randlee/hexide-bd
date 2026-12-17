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
        stdin = json.dumps(request)
        if name == "task.close":
            reply = json.loads(close.run(stdin, tmp_path, forbidden))
        else:
            hook = HOOKS["task.assign"] if name == "task.assign" else start
            reply = json.loads(hook.run(stdin, tmp_path, forbidden))
    assert reply == {"success": True, "message": "ok", "findings": []}


@pytest.mark.parametrize("name", ["task.assign", "task.start", "task.close", "cron"])
def test_doctor_reports_missing_bootstrap_as_failure(
    name, monkeypatch, tmp_path, capsys
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.stdin", io.StringIO('{"hook":"doctor"}'))
    runpy.run_path(str(ROOT / "skills/hexide-bd-lite/scripts" / f"{name}.py"))
    out, err = capsys.readouterr()
    reply = json.loads(out)
    assert set(reply) == {"success", "message", "findings"}
    assert reply["success"] is False and reply["findings"] == []
    assert "atm-bd install" in reply["message"]
    assert ("PHASE_CONFIG_INVALID" in err) == (name == "cron")
