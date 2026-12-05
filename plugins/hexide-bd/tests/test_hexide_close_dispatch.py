"""Close completion hands scheduling to cron (close-flow accept edge)."""

import importlib.util
from pathlib import Path
from unittest.mock import patch

import yaml

SCRIPT = (
    Path(__file__).parents[1] / "skills/hexide-bd/scripts/hexide_task_close_hook.py"
)
spec = importlib.util.spec_from_file_location("hexide_close", SCRIPT)
close = importlib.util.module_from_spec(spec)
spec.loader.exec_module(close)


def test_accepted_close_triggers_cron_without_selecting_or_assigning_work():
    diagram = yaml.safe_load(
        (SCRIPT.parent / "diagrams/dev-fix-close.yaml").read_text()
    )
    expected = diagram["outcomes"]["accept"]
    request = {"task_id": "hxd-dev", "task_op": {"outcome": "completed"}}
    envelope = {
        "hook": "task.close",
        "phase": "test",
        "caller": {"identity": "dev"},
        "request": request,
    }
    bead = {"id": "hxd-dev", "issue_type": "task", "labels": ["hexide-lite"]}
    with (
        patch.object(close, "phase_file", return_value={"root": "hxd-root"}),
        patch.object(close, "show", return_value=bead),
        patch.object(close, "under_root", return_value=True),
        patch.object(close, "check_bead") as check_bead,
        patch.object(close, "check_inbox") as check_inbox,
        patch.object(
            close,
            "run",
            side_effect=AssertionError("close must not query ready beads or ATM tasks"),
        ),
    ):
        reply = close.hook(envelope)
        assert reply["result"] == expected["result"]
        assert [action["command"] for action in reply["atm-action"]] == expected[
            "actions"
        ]
        assert reply == {
            "result": "handled",
            "atm-action": [
                {"command": "task.close", "request": request},
                {
                    "command": "cron.trigger",
                    "request": {"phase": "test", "delay_secs": 0},
                },
            ],
        }
        check_bead.assert_called_once_with(bead, "dev")
        check_inbox.assert_called_once_with("dev")
