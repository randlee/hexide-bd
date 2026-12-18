"""Test-only profile adapters for the released compiler hook stage."""

from contextlib import redirect_stderr
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import pytest
from atm_bd_types import HookReply, Status
from hexide_test_support import ROOT, load
from hexide_bd_tests import PhaseProfile

import test_hexide_close_dispatch as close_harness
import test_simple_cron_diagram as cron_harness
import test_hook_strategy as strategy


def _controlled(run):
    def adapter(scenario):
        with TemporaryDirectory(prefix="hexide-hook-") as directory:
            with pytest.MonkeyPatch.context() as patch:
                root = Path(directory)
                patch.chdir(root)
                patch.setattr(load("hexide_hook_io"), "monotonic", lambda: 100.0)
                return _normalise(run(scenario, root, patch))

    return adapter


def _observation(reply, warnings=""):
    if warnings:
        reply = {**reply, "error": warnings.partition(":")[0]}
    return reply


def _normalise(reply):
    error = reply.get("error") or reply.get("message", "").partition(":")[0]
    return {
        "result": reply["result"],
        "error": error or None,
        "actions": reply.get(
            "actions", [a["command"] for a in reply.get("atm-action", [])]
        ),
    }


@_controlled
def dev(scenario, root, patch):
    warnings = io.StringIO()
    with redirect_stderr(warnings):
        reply, _ = close_harness.execute(root, scenario)
    return _observation(reply, warnings.getvalue())


@_controlled
def qa(scenario, root, patch):
    original = close_harness.envelope

    def envelope(values):
        payload = original(values)
        findings = {"none": [], "ill-typed": "x"}.get(scenario["findings"])
        values = payload["request"]["message_source"]["Template"]["explicit_values"]
        certify = {"certify": values["certify"]} if "certify" in values else {}
        values.clear()
        values.update(
            findings=[{"id": "p-1"}] if findings is None else findings, **certify
        )
        payload["request"]["message_source"] = close_harness.template(
            "findings-audit-close"
            if scenario["route"] == "findings-audit"
            else "qa-close",
            values,
        )
        return payload

    record = json.loads((ROOT / "tests/fixtures/bd-show-finding.json").read_text())[0]
    record.update(
        id="p-1",
        status="closed" if scenario["findings"] == "closed" else "open",
        parent="bo-root.task" if scenario["findings"] == "misplaced" else "bo-root",
    )
    if scenario["findings"] == "not-poured":
        record["labels"].remove("stage:finding")
    patch.setattr(close_harness, "envelope", envelope)
    stage = {"dev-fix": "dev", "findings-audit": "findings-audit"}.get(
        scenario["route"], "qa"
    )
    if stage == "dev":  # Check the QA hook's scope, as in test_qa_close_diagram.
        patch.setattr(
            close_harness.close.dev, "run", lambda *args: HookReply.not_applicable()
        )
    reply, _ = close_harness.execute(
        root, scenario, stage=stage, finding_records=[record]
    )
    return reply


@_controlled
def start(scenario, root, patch):
    owner = {"other": "someone", "none": None}.get(scenario["assignee"], "dev")
    return strategy.call("task.start", root, scenario, assignee=owner)[0]


@_controlled
def assign(scenario, root, patch):
    owner = {"other": "someone", "none": None}.get(scenario["assignee"], "dev")
    return strategy.call("task.assign", root, scenario, assignee=owner)[0]


@_controlled
def cron(scenario, root, patch):
    work = cron_harness.row(
        "work", blockers=("blocker",) if scenario["ready"] == "not-ready" else ()
    )
    work = cron_harness.replace(
        work,
        template=None if scenario["template"] == "missing" else work.template,
        metadata={**work.metadata, "branch": "wave/1"},
    )
    rows = [work]
    parent = scenario["parent"]
    if parent != "no-child":
        rows += [
            cron_harness.row(
                "parent",
                Status.IN_PROGRESS,
                blockers=("blocker",) if parent == "blocked" else (),
                assignee=None,
                issue_type="bug" if parent == "not-closable" else "epic",
            ),
            cron_harness.row(
                "child",
                Status.OPEN if parent == "open-child" else Status.CLOSED,
                "parent",
                assignee=None,
            ),
        ]
    cache = cron_harness.FakeCache(
        [] if scenario["phase"] == "other" else rows,
        fail=scenario["cache"] == "read-fails",
    )
    tasks = (
        [
            {"task_id": f"existing-{n}", "assignee": "dev", "state": "active"}
            for n in range(2)
        ]
        if scenario["load"] == "at-cap"
        else []
    )
    patch.setattr(cron_harness, "ACTIVE_READER", [None])
    read = cache.reader(
        lambda *args: (
            {
                "members": []
                if scenario["roster"] == "missing"
                else [{"name": "dev", "extra": {}}]
            }
            if args[1] == "members"
            else tasks
        )
    )

    def runner(args, **kwargs):
        assert args[0] in ("bd", "atm")
        return subprocess.CompletedProcess(args, 0, json.dumps(read(*args)), "")

    def git(args, **kwargs):
        listing = "worktree /main\nHEAD a\nbranch refs/heads/develop\n"
        if scenario["worktree"] == "found":
            listing += "\nworktree /wave\nHEAD b\nbranch refs/heads/wave/1\n"
        return subprocess.CompletedProcess(args, 0, listing, "")

    patch.setattr(subprocess, "run", runner)
    patch.setattr(cron_harness.cron.time, "monotonic", lambda: 100.0)
    patch.setattr(
        cron_harness.cron, "files", lambda name: ROOT.parent / "hexide-bd-swarm"
    )
    try:
        reply = cron_harness.cron.run(
            {
                "hook": f"cron.{scenario['event']}",
                "phase": "p",
                "team": "t",
                "caller": {"identity": "lead"},
            },
            values=lambda bead: cron_harness.cron.worktree_values(
                bead,
                lookup=lambda branch: cron_harness.cron.worktree_for(
                    branch, runner=git
                ),
            ),
            profile=f"hexide-bd-{scenario['profile']}",
        )
    except SystemExit as error:
        return {
            "result": "none"
            if error.code == 1 and scenario["cache"] == "read-fails"
            else f"exit:{error.code}"
        }
    if scenario["event"] == "stop":
        assert reply == {"stop": False}
        assert cache.calls == []
        return {"result": "none"}
    if scenario["cache"] == "read-fails":
        return {"result": "missing failure"}
    if cache.closes:
        return {"result": "action", "actions": ["bd.close"]}
    if any(a["command"] == "task.assign" for a in reply.get("atm-action", [])):
        return {"result": "action", "actions": ["task.assign"]}
    return {"result": "none"}


ADAPTERS = {
    "dev-fix-close": dev,
    "qa-close": qa,
    "task-start": start,
    "task-assign": assign,
    "cron": cron,
    "task-refused": dev,
}


class AdapterProfile(PhaseProfile):
    """Supply deterministic adapters only inside the source test suite."""

    def hook_adapters(self):
        return {f"diagrams/{name}.yaml": run for name, run in ADAPTERS.items()}
