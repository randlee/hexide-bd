"""Controlled tests for ATM's cleared-environment Python entry points."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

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
    assert bootstrap.ensure_atm_bd(hook=True) is False
    out, err = capsys.readouterr()
    assert json.loads(out) == {"result": "not-applicable"}
    assert "atm-bd install" in err
    with pytest.raises(SystemExit) as exc:
        bootstrap.ensure_atm_bd(hook=False)
    assert exc.value.code == 1
    out, err = capsys.readouterr()
    assert not out and "atm-bd install" in err


def test_recorded_interpreter_is_used_for_same_entry_and_arguments(
    tmp_path, monkeypatch
):
    record = tmp_path / ".atm-bd/installed.toml"
    record.parent.mkdir()
    interpreter = str(Path(sys.executable).absolute())
    record.write_text(f"[atm-bd]\npython = {json.dumps(interpreter)}\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(bootstrap.sys, "executable", str(tmp_path / "other-python"))
    monkeypatch.setattr(
        bootstrap.sys, "argv", [str(ROOT / "task_start_hook.py"), "arg"]
    )
    calls = []

    class ExecCalled(Exception):
        pass

    def execv(path, args):
        calls.append((path, args))
        raise ExecCalled

    monkeypatch.setattr(bootstrap.os, "execv", execv)
    with pytest.raises(ExecCalled):
        bootstrap.ensure_atm_bd(hook=True)
    assert calls == [
        (
            interpreter,
            [
                interpreter,
                str(ROOT / "task_start_hook.py"),
                "arg",
            ],
        )
    ]


@pytest.mark.parametrize(
    "entry", ["task_start_hook.py", "task_close_hook.py", "phase_cron.py"]
)
def test_entrypoint_reexecutes_with_recorded_python_from_cleared_env(tmp_path, entry):
    record = tmp_path / ".atm-bd/installed.toml"
    record.parent.mkdir()
    record.write_text(f"[atm-bd]\npython = {json.dumps(sys.executable)}\n")
    shim = tmp_path / "python3"
    shim.symlink_to(sys.executable)
    result = subprocess.run(
        [str(shim), str(ROOT / entry)],
        input="{}",
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
        check=True,
    )
    reply = json.loads(result.stdout)
    if entry == "phase_cron.py":
        assert (
            reply["result"] == "pass-through"
            and reply["cron-output"][0]["kind"] == "error"
        )
    else:
        assert reply["result"] == "refused" and reply["message"].startswith(
            "REQUEST_INVALID:"
        )
