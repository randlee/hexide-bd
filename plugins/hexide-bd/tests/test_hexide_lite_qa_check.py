"""hexide-lite close hook: QA check beads. Deterministic: bd, atm and git are replaced by a table of canned
outputs keyed by the exact command, so no process, network or timing is involved."""

import importlib.util
import json
from pathlib import Path

import pytest

LITE = Path(__file__).resolve().parents[1] / "skills" / "hexide-lite"
spec = importlib.util.spec_from_file_location(
    "hook", LITE / "scripts" / "hexide_task_close_hook.py"
)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)

WT = "/wt"
FIX = {
    "id": "p.ty.1",
    "issue_type": "task",
    "labels": ["hexide-lite", "wave:1"],
    "assignee": "dev1",
    "status": "closed",
    "close_reason": "not_reproducible: test_x",
    "parent": "p.ty",
    "metadata": {"worktree": WT, "base_commit": "b0"},
}
CHECK = {
    "id": "p.ty.2",
    "issue_type": "task",
    "labels": ["hexide-lite", "qa-check", "wave:1"],
    "assignee": "quality-mgr",
    "status": "open",
    "parent": "p.ty",
    "metadata": {
        "checks": "p.ty.1",
        "worktree": WT,
        "reviewer": "hexide-review",
        "file": "crates/ty/src/lib.rs",
    },
}
FEATURE = {
    "id": "p.ty",
    "parent": "p",
    "metadata": {"module": "ty", "paths": ["crates/ty"], "commands": "cargo test"},
}


@pytest.fixture
def env(monkeypatch, tmp_path):
    beads = {b["id"]: b for b in (FIX, CHECK, FEATURE)}
    table = {
        ("atm", "list", "--pending-ack", "--as", "dev1", "--json"): json.dumps(
            {"bucket_counts": {}}
        ),
        ("atm", "list", "--pending-ack", "--as", "quality-mgr", "--json"): json.dumps(
            {"bucket_counts": {}}
        ),
        (
            "bd",
            "ready",
            "-l",
            "hexide-lite",
            "--assignee",
            "dev1",
            "-n",
            "0",
            "--json",
        ): "[]",
        (
            "bd",
            "ready",
            "-l",
            "hexide-lite",
            "--assignee",
            "quality-mgr",
            "-n",
            "0",
            "--json",
        ): "[]",
        ("atm", "task", "list", "--as", "dev1", "--json"): "[]",
        ("atm", "task", "list", "--as", "quality-mgr", "--json"): "[]",
        ("git", "rev-parse", "--abbrev-ref", "HEAD"): "wave-1",
        ("git", "rev-parse", "origin/wave-1"): "c0ffee" * 6 + "abcd",
    }
    state = {"ready_checks": [CHECK]}

    def run(*cmd, cwd=None):
        if cmd[:2] == ("bd", "show"):
            return json.dumps([beads[cmd[2]]])
        if cmd == ("bd", "ready", "-l", "qa-check", "-n", "0", "--json"):
            return json.dumps(state["ready_checks"])
        return table[cmd]

    monkeypatch.setattr(hook, "run", run)
    tpl = tmp_path / "templates"
    tpl.mkdir()
    (tpl / "dev-assignment.xml.j2").write_text("dev")
    (tpl / "qa-check.xml.j2").write_text("qa")
    custom = {
        "root": "p",
        "lead": "lead",
        "assignment": tpl / "dev-assignment.xml.j2",
        "retry_limit": "r",
    }
    monkeypatch.setattr(hook, "phase_file", lambda phase: custom)
    return beads, state


def envelope(task, caller):
    return {
        "hook": "task.close",
        "phase": "x",
        "team": "t",
        "caller": {"identity": caller},
        "request": {"task_id": task},
    }


def test_closing_a_fix_assigns_its_check_with_the_head_at_dispatch(env):
    out = hook.hook(envelope("p.ty.1", "dev1"))
    assert out["result"] == "handled"
    assigns = [a for a in out["atm-action"] if a["command"] == "task.assign"]
    assert len(assigns) == 1
    req = assigns[0]["request"]
    assert req["to"]["agent"] == "quality-mgr" and req["task_id"] == "p.ty.2"
    vals = req["message_source"]["Template"]["var_file_values"]
    assert (
        vals["head"] == "c0ffee" * 6 + "abcd"
    )  # the pushed head now, not the fix commit
    assert (
        vals["checks"] == "p.ty.1"
        and vals["reviewer"] == "hexide-review"
        and vals["file"] == "crates/ty/src/lib.rs"
    )
    assert req["message_source"]["Template"]["canonical_template_path"].endswith(
        "qa-check.xml.j2"
    )


def test_a_check_for_another_fix_is_not_assigned(env):
    _, state = env
    state["ready_checks"] = [
        dict(CHECK, metadata=dict(CHECK["metadata"], checks="p.ty.9"))
    ]
    out = hook.hook(envelope("p.ty.1", "dev1"))
    assert [a["command"] for a in out["atm-action"]] == ["task.close"]


def test_reviewer_defaults_to_req_qa(env):
    _, state = env
    meta = {k: v for k, v in CHECK["metadata"].items() if k not in ("reviewer", "file")}
    state["ready_checks"] = [dict(CHECK, metadata=meta)]
    vals = hook.hook(envelope("p.ty.1", "dev1"))["atm-action"][1]["request"][
        "message_source"
    ]["Template"]["var_file_values"]
    assert vals["reviewer"] == "req-qa"


@pytest.mark.parametrize(
    "reason,result",
    [
        ("verified at abc1234", "handled"),
        ("failed: p.ty.7", "handled"),
        ("fixed at abc1234", "refused"),
        ("looks fine", "refused"),
    ],
)
def test_a_check_closes_verified_or_failed(env, reason, result):
    beads, state = env
    beads["p.ty.2"] = dict(CHECK, status="closed", close_reason=reason)
    state["ready_checks"] = []
    assert hook.hook(envelope("p.ty.2", "quality-mgr"))["result"] == result


@pytest.mark.parametrize(
    "phase_profile,profile_name,applies",
    [
        ("hexide-lite", "hexide-lite", True),
        ("atm-bd-lite", "hexide-lite", False),
        ("hexide-lite", "other", False),
    ],
)
def test_phase_file_applies_only_to_hexide_lite(
    monkeypatch, tmp_path, phase_profile, profile_name, applies
):
    (tmp_path / ".atm-bd").mkdir()
    (tmp_path / "prof").mkdir()
    (tmp_path / ".atm-bd" / "phase-x.toml").write_text(
        f'profile = "{phase_profile}"\nprofile_path = "prof/profile.toml"\nroot = "p"\nlead = "lead"\n'
    )
    (tmp_path / "prof" / "profile.toml").write_text(
        f'name = "{profile_name}"\n[templates]\nassignment = "t.j2"\n'
    )
    monkeypatch.chdir(tmp_path)
    got = hook.phase_file("x")
    assert (got is not None) == applies
    if applies:
        assert got["root"] == "p" and got["assignment"] == tmp_path / "prof" / "t.j2"


def test_phase_file_missing_is_not_applicable(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert hook.phase_file("x") is None


@pytest.mark.parametrize(
    "chain,expected",
    [
        ({"a": {"parent": "p"}}, True),
        ({"a": {"parent": "q"}, "q": {}}, False),
        ({"a": {"parent": "b"}, "b": {"parent": "p"}}, True),
        ({"a": {}}, False),
    ],
)
def test_under_root_follows_the_parent_chain(monkeypatch, chain, expected):
    monkeypatch.setattr(hook, "show", lambda bead_id: chain[bead_id])
    assert hook.under_root(chain["a"], "p") is expected
