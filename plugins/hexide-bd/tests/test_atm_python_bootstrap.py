"""Controlled tests for ATM's cleared-environment Python launchers.

The old-Python launcher test needs ATM_TEST_OLD_PYTHON set to a Python 3.8-3.10
(e.g. `uv python find 3.10`); CI sets it."""

import io
import os
import sys
from pathlib import Path

import pytest

from conftest import fake_selector

ROOT = Path(__file__).resolve().parents[1]


def test_installed_cron_uses_selected_python(tmp_path, monkeypatch):
    import runpy

    fake_selector(tmp_path, Path(sys.executable).absolute())
    monkeypatch.chdir(tmp_path)
    calls = []

    class ExecCalled(BaseException):
        pass

    def execv(path, args):
        calls.append((path, args))
        raise ExecCalled

    monkeypatch.setattr(os, "execv", execv)
    with pytest.raises(ExecCalled):
        runpy.run_path(str(ROOT / "skills/hexide-bd-lite/scripts/cron.py"))
    interpreter = str(Path(sys.executable).absolute())
    assert calls == [
        (interpreter, [interpreter, "-m", "hexide_bd.simple_cron", "hexide-bd-lite"])
    ]


def test_installed_cron_without_recorded_python_fails_visibly(
    tmp_path, monkeypatch, capsys
):
    import runpy

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.stdin", io.StringIO('{"hook": "cron.tick"}'))
    with pytest.raises(SystemExit) as failed:
        runpy.run_path(str(ROOT / "skills/hexide-bd-lite/scripts/cron.py"))
    out, err = capsys.readouterr()
    assert failed.value.code == 1 and out == ""
    assert "atm-bd install" in err
