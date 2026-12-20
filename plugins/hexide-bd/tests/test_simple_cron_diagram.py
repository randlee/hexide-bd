"""Drive each cron diagram edge with a controlled bd and ATM roster."""

import json
import subprocess
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from atm_bd_types import Stage, Status

ROOT = Path(__file__).parents[1]
from hexide_test_support import load

cron = load("simple_cron")
from hexide_bd_tests import PhaseProfile

DIAGRAM = yaml.safe_load((ROOT / "diagrams/cron.yaml").read_text())
EDGES = [edge for node in DIAGRAM["decisions"] for edge in node["edges"]]


def install_close_templates(repo):
    installed = repo / ".claude/references"
    installed.mkdir(parents=True)
    for name in ("dev-fixed.md.j2", "dev-not-reproducible.md.j2"):
        (installed / name).write_bytes((ROOT / "references" / name).read_bytes())


@dataclass(frozen=True)
class Row:
    id: str
    status: Status
    priority: int
    stage: Stage
    assignee: str | None
    parent_id: str | None
    open_blockers: tuple[str, ...]
    template: str | None = None
    issue_type: str | None = None
    metadata: dict = field(default_factory=dict)

    def bd(self):
        deps = [{"depends_on_id": b, "type": "blocks"} for b in self.open_blockers]
        return {
            "id": self.id,
            "status": self.status.as_str(),
            "priority": self.priority,
            "assignee": self.assignee,
            "parent": self.parent_id,
            "issue_type": self.issue_type,
            "dependencies": deps,
            "metadata": {**self.metadata, "template": self.template},
        }


def row(
    id,
    status=Status.OPEN,
    parent=None,
    blockers=(),
    assignee="dev",
    template="references/dev-assignment.xml.j2",
    issue_type="task",
):
    return Row(
        id,
        status,
        1,
        Stage.DEV,
        assignee,
        parent,
        blockers,
        template,
        issue_type,
        metadata={
            "phase": "p",
            "worktree_path": "/worktree",
            "base_commit": "abc123",
            "module": "example",
            "paths": "src/example",
            "commands": "pytest",
            "phase_lead": "lead",
            "retry_limit": "10 tries",
        },
    )


SCOPE = ("-l", "phase-p", "--exclude-label", "anchor", "-n", "0", "--json")
ACTIVE_READER = [None]


class FakeCache:
    """Controlled bd: list --all, ready (open, blockers closed) and close."""

    def __init__(self, rows, fail=False):
        self.rows, self.fail, self.closes, self.calls = rows, fail, [], []

    def reader(self, atm):
        def read(*args):
            if args[0] != "bd":
                return atm(*args)
            self.calls.append(args)
            if self.fail:
                raise RuntimeError("controlled read failure")
            closed = {b.id for b in self.rows if b.status == Status.CLOSED}
            args = args[:1] + args[2:] if args[1:2] == ("--readonly",) else args
            if args[1] == "close":
                self.closes.append(args[2])
                return {"id": args[2]}
            if args[1] == "list":
                return [b.bd() for b in self.rows]
            return [
                b.bd()
                for b in self.rows
                if b.status == Status.OPEN and set(b.open_blockers) <= closed
            ]

        ACTIVE_READER[0] = read
        return read


@pytest.fixture(autouse=True)
def controlled_commands(monkeypatch):
    # Remove when atm-bd exposes a runner: https://github.com/randlee/atm-bd/issues/369
    monkeypatch.setattr(
        cron.cron_collect, "worktrees_by_branch", lambda repo, deadline=None: {}
    )
    real_run = subprocess.run
    ACTIVE_READER[0] = None

    def run(args, **kwargs):
        if ACTIVE_READER[0] is not None and args[0] in ("bd", "atm"):
            return subprocess.CompletedProcess(
                args, 0, json.dumps(ACTIVE_READER[0](*args)), ""
            )
        return real_run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", run)


@pytest.mark.parametrize("edge", EDGES, ids=lambda edge: edge["id"])
def test_diagram_edges_match_cron(edge, capsys, monkeypatch):
    scenario = {**DIAGRAM["baseline"], **edge.get("given", {})}
    work = row(
        "work", blockers=("blocker",) if scenario["ready"] == "not-ready" else ()
    )
    work = replace(
        work,
        template=None if scenario["template"] == "missing" else work.template,
        metadata={**work.metadata, "branch": "wave/phase-a-1"},
    )
    rows = [work]
    parent = scenario.get("parent", "no-child")  # parent close removed (Rand 18 Dec)
    if parent != "no-child":
        rows += [
            row(
                "parent",
                Status.IN_PROGRESS,
                blockers=("blocker",) if parent == "blocked" else (),
                assignee=None,
                issue_type="bug" if parent == "not-closable" else "epic",
            ),
            row(
                "child",
                Status.OPEN if parent == "open-child" else Status.CLOSED,
                "parent",
                assignee=None,
            ),
        ]
    tasks = (
        [
            {"task_id": f"existing-{n}", "assignee": "dev", "state": "active"}
            for n in range(2)
        ]
        if scenario["load"] == "at-cap"
        else []
    )
    cache = FakeCache(
        [] if scenario["phase"] == "other" else rows,
        fail=scenario["cache"] == "read-fails",
    )

    def read(*args):
        return (
            {
                "members": []
                if scenario["roster"] == "missing"
                else [{"name": "dev", "extra": {}}]
            }
            if args[1] == "members"
            else tasks
        )

    def git(args, **kwargs):
        listing = "worktree /main\nHEAD a\nbranch refs/heads/develop\n"
        if scenario["worktree"] == "found":
            listing += "\nworktree /wave\nHEAD b\nbranch refs/heads/wave/phase-a-1\n"
        return subprocess.CompletedProcess(args, 0, listing, "")

    profile = f"hexide-bd-{scenario['profile']}"
    values = lambda bead: cron.worktree_values(
        bead,
        lookup=lambda branch: cron.worktree_for(
            branch,
            worktrees={"wave/phase-a-1": "/wave"}
            if scenario["worktree"] == "found"
            else {},
        ),
    )
    envelope = {
        "hook": f"cron.{scenario['event']}",
        "phase": "p",
        "team": "t",
        "caller": {"identity": "lead"},
    }
    if edge["id"] == "cache.fails":  # skip the tick, never crash the team (Rand 18 Dec)
        cache.reader(read)
        assert cron.run(envelope, values=values, profile=profile) == {
            "result": "pass-through"
        }
        err = capsys.readouterr().err
        assert err == "cron skipped tick: RuntimeError('controlled read failure')\n"
        return
    cache.reader(read)
    reply = cron.run(envelope, values=values, profile=profile)
    assignments = [a["request"]["task_id"] for a in reply.get("atm-action", [])]
    if edge["id"] == "cron.stop":
        assert reply == {"stop": False}
        assert cache.calls == []
        assert capsys.readouterr().err == ""
        return
    if edge["id"] == "phase.other":
        assert reply == {"result": "pass-through"} and not cache.closes
    elif edge["id"] in (
        "ready.no",
        "load.cap",
        "cron.skip.no-template",
        "cron.skip.not-on-roster",
        "cron.skip.no-worktree",
    ):
        assert "work" not in assignments
    else:
        assert "work" in assignments
        source = reply["atm-action"][0]["request"]["message_source"]["Template"]
        assert source["explicit_values"]["assigned_by"] == f"{profile}.cron"
    assert capsys.readouterr().err == ""
    assert cache.calls == [("bd", "ready", *SCOPE)] and not cache.closes


@pytest.mark.parametrize("maximum", [1, 3])
def test_cap_uses_roster_maximum(maximum):
    cache = FakeCache([row(f"work-{i}") for i in range(8)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {"max_tasks": maximum}}]}
            if args[1] == "members"
            else []
        )

    cache.reader(read)
    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
    )
    assert len(reply["atm-action"]) == 2 * maximum


def test_qa_roster_max_three_allows_six_assignments():
    cache = FakeCache([row(f"qa-{i}", assignee="qa") for i in range(8)])

    def read(*args):
        if args[1] == "members":
            return {"members": [{"name": "qa", "extra": {"max_tasks": 3}}]}
        return []

    cache.reader(read)
    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
    )
    assert len(reply["atm-action"]) == 6
    assert all(a["request"]["to"]["agent"] == "qa" for a in reply["atm-action"])


def test_cron_assigns_through_pour_template(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    install_close_templates(tmp_path)
    metadata = {
        "phase": "p",
        "template": "references/dev-assignment.xml.j2",
        "branch": "wave/phase-a-1",
        "base_commit": "abc",
        "module": "m",
        "paths": "src",
        "commands": "test",
        "phase_lead": "lead",
        "retry_limit": "1",
    }

    fake = FakeCache([replace(row("work"), metadata=metadata)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    fake.reader(read)
    result = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        lambda bead: cron.worktree_values(
            bead, {"wave/phase-a-1": "/wave"}.__getitem__
        ),
    )
    source = result["atm-action"][0]["request"]["message_source"]["Template"]
    template = Path(source["canonical_template_path"])
    assert template == ROOT / metadata["template"]  # real file behind assets/
    assert bytes(source["raw_file_bytes"]) == template.read_bytes()
    values = source["explicit_values"]
    assert values["assigned_by"] == "hexide-bd-lite.cron"
    assert values["task_id"] == "work"
    assert values["worktree_path"] == "/wave"
    assert "beads_repo" not in values
    var_file = tmp_path / "vars.json"
    var_file.write_text(json.dumps(values))
    check = ["sc-compose", "validate", "--file", str(template), "--var-file"]
    check += [str(var_file), "--check-render", "--strict"]
    assert (
        subprocess.run(
            check, check=False, capture_output=True, cwd=ROOT.parent.parent
        ).returncode
        == 0
    )
    rendered = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(template),
            "--var-file",
            str(var_file),
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT.parent.parent,
    ).stdout
    assert f"{values['templates']}/dev-fixed.md.j2" in rendered
    assert f"{values['templates']}/dev-not-reproducible.md.j2" in rendered


def test_cron_never_sends_description_as_prompt():
    fake = FakeCache([row("work", template=None)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    fake.reader(read)
    result = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
    )
    assert result == {"result": "pass-through"}


# ATM cron.stop contract (atm docs cron.md, fixture reply.stop-false): the reply
# must carry a boolean "stop"; anything else is HOOK.MALFORMED and no tick runs.
def test_cron_stop_reply_is_boolean_stop():
    out = subprocess.run(
        [
            sys.executable,
            "-c",
            f"import sys, runpy; sys.path.insert(0, {str(ROOT / 'tests')!r}); import hexide_test_support; runpy.run_module('hexide_bd_tests.simple_cron', run_name='__main__')",
        ],
        check=False,
        input=json.dumps({"hook": "cron.stop"}),
        capture_output=True,
        text=True,
    )
    assert json.loads(out.stdout) == {"stop": False}


@pytest.mark.parametrize(
    "hook,reply",
    [("cron.stop", {"stop": False}), ("cron.tick", {"result": "pass-through"})],
)
def test_cron_script_fallback_reply_shape(tmp_path, hook, reply):
    script = ROOT / "skills/hexide-bd-lite/scripts/cron.py"
    out = subprocess.run(
        [sys.executable, str(script)],
        check=False,
        cwd=tmp_path,
        input=json.dumps({"hook": hook}),
        capture_output=True,
        text=True,
    )
    assert (
        "PHASE_CONFIG_INVALID step=bootstrap: select hexide-bd-lite python"
        in out.stderr
    )
    assert out.returncode == 0 and json.loads(out.stdout) == reply


def test_non_roster_assignee_and_templateless_bead_are_skipped(capsys):
    cache = FakeCache(
        [row("human", assignee="randlee"), row("bare", template=None), row("work")]
    )

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    cache.reader(read)
    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
    )
    assert [a["request"]["task_id"] for a in reply["atm-action"]] == ["work"]
    ctx = SimpleNamespace(
        config=SimpleNamespace(phase="p"),
        profile="hexide-bd-lite",
        beads_repo=Path.cwd(),
        team="t",
        identity="lead",
    )
    assert sorted(PhaseProfile().queue_warnings(ctx)) == [
        "skipped bare: no template",
        "skipped human: randlee is not on the ATM roster",
    ]
    assert capsys.readouterr().err == ""


def test_failed_bd_call_names_step_command_and_reason(monkeypatch, capsys):
    def fake_run(args, **kwargs):
        if args[0] == "bd":
            return subprocess.CompletedProcess(args, 1, "", "database locked\n")
        out = {"members": []} if args[1] == "members" else []
        return subprocess.CompletedProcess(args, 0, json.dumps(out), "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    reply = cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}})
    assert reply == {"result": "pass-through"}  # skip the tick, never crash the team
    command = "bd ready -l phase-p --exclude-label anchor -n 0 --json"
    assert capsys.readouterr().err == (
        f"cron skipped tick: BdError('bd command failed: {command}: "
        f"database locked. Run `{command}` in the repo; "
        "check bd is on PATH and the phase beads db opens.')\n"
    )


def test_cron_calls_share_one_tick_deadline(monkeypatch):
    clock, timeouts = [100.0], []

    def fake_run(args, **kwargs):
        timeouts.append(kwargs["timeout"])
        clock[0] += 9  # each call takes 9 s of controlled time
        out = {"members": []} if args[1] == "members" else []
        return subprocess.CompletedProcess(args, 0, json.dumps(out), "")

    monkeypatch.setattr(cron.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(subprocess, "run", fake_run)
    reply = cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}})
    assert timeouts == [28, 19, 10]  # bd ready, atm members, atm task list
    assert reply == {"result": "pass-through"}


def test_cron_holds_assign_when_branch_has_no_worktree(tmp_path, capsys, monkeypatch):
    import subprocess

    def git(args, **kwargs):
        listing = "worktree /main\nHEAD a\nbranch refs/heads/develop\n"
        return subprocess.CompletedProcess(args, 0, listing, "")

    metadata = {
        "template": "references/dev-assignment.xml.j2",
        "branch": "wave/phase-a-2",
    }
    fake = FakeCache([replace(row("work"), metadata=metadata)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    fake.reader(read)
    monkeypatch.setattr(
        cron.cron_collect, "worktrees_by_branch", lambda repo, deadline=None: {}
    )
    result = cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}})
    assert result == {"result": "pass-through"}
    ctx = SimpleNamespace(
        config=SimpleNamespace(phase="p"),
        profile="hexide-bd-lite",
        beads_repo=Path.cwd(),
        team="t",
        identity="lead",
    )
    assert sorted(PhaseProfile().queue_warnings(ctx)) == [
        "skipped work: no worktree for branch wave/phase-a-2; create it with the sc-git-worktree skill"
    ]
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(
    "states,expected",
    [(["assigned", "active", "completed"], 0), (["completed", "cancelled"], 2)],
)
def test_capacity_counts_existing_assigned_and_active_tasks(states, expected, capsys):
    cache = FakeCache([row(f"work-{i}") for i in range(3)])
    tasks = [
        {"task_id": f"existing-{i}", "assignee": "dev", "state": state}
        for i, state in enumerate(states)
    ]
    cache.reader(
        lambda *args: (
            {"members": [{"name": "dev", "extra": {"max_tasks": 1}}]}
            if args[1] == "members"
            else tasks
        )
    )
    reply = cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}})
    assert len(reply.get("atm-action", [])) == expected
    assert capsys.readouterr().err == ""


def test_tick_collects_worktrees_once_for_all_assignments(monkeypatch):
    rows = [
        replace(row(name), metadata={"branch": "wave/phase-a-1"})
        for name in ("one", "two")
    ]
    fake = FakeCache(rows)
    fake.reader(
        lambda *args: (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )
    )
    calls = []

    def collect(repo, deadline):
        calls.append((repo, deadline))
        return {"wave/phase-a-1": "/wave"}

    monkeypatch.setattr(cron.cron_collect, "worktrees_by_branch", collect)
    reply = cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}})
    assert len(calls) == 1
    assert len(reply["atm-action"]) == 2
    assert all(
        a["request"]["message_source"]["Template"]["explicit_values"]["worktree_path"]
        == "/wave"
        for a in reply["atm-action"]
    )


def test_worktree_collection_failure_skips_tick(monkeypatch, capsys):
    def fail(repo, deadline):
        raise ValueError("controlled git failure")

    monkeypatch.setattr(cron.cron_collect, "worktrees_by_branch", fail)
    monkeypatch.setattr(
        cron, "Bd", lambda *a, **k: pytest.fail("failed lookup reached bd")
    )
    assert cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}}) == {
        "result": "pass-through"
    }
    assert (
        capsys.readouterr().err
        == "cron skipped tick: ValueError('controlled git failure')\n"
    )
