"""Controlled tests for ATM's cleared-environment Python launchers.

The old-Python launcher test needs ATM_TEST_OLD_PYTHON set to a Python 3.8-3.10
(e.g. `uv python find 3.10`); CI sets it."""

import importlib.util
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import fake_selector

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "hexide_bootstrap_test", ROOT / "atm_bd_bootstrap.py"
)
bootstrap = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bootstrap)


def test_missing_interpreter_fails_open_for_hooks_and_reports_cron(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.chdir(tmp_path)
    bootstrap.launch("task_start_hook_impl.py", hook=True)
    out, err = capsys.readouterr()
    assert json.loads(out) == {"result": "not-applicable"}
    assert "atm-bd install" in err
    with pytest.raises(SystemExit) as exc:
        bootstrap.launch("simple_cron.py", hook=False)
    assert exc.value.code == 1
    out, err = capsys.readouterr()
    assert not out and "atm-bd install" in err


def test_recorded_interpreter_is_used_for_implementation_and_arguments(
    tmp_path, monkeypatch
):
    record = tmp_path / ".atm-bd/python"
    record.parent.mkdir()
    interpreter = str(Path(sys.executable).absolute())
    record.write_text(interpreter + "\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        bootstrap.sys, "argv", [str(ROOT / "task_start_hook.py"), "arg"]
    )
    calls = []

    class ExecCalled(BaseException):
        pass

    def execv(path, args):
        calls.append((path, args))
        raise ExecCalled

    monkeypatch.setattr(bootstrap.os, "execv", execv)
    with pytest.raises(ExecCalled):
        bootstrap.launch("task_start_hook_impl.py", hook=True)
    assert calls == [
        (interpreter, [interpreter, str(ROOT / "task_start_hook_impl.py"), "arg"])
    ]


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
    assert calls == [(interpreter, [interpreter, "-m", "hexide_bd.simple_cron"])]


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
