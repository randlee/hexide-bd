"""Drive each cron diagram edge with a controlled bd and ATM roster."""

import importlib.util
import json
import subprocess
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest
import yaml
from atm_bd_types import Stage, Status

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("simple_cron", ROOT / "simple_cron.py")
cron = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cron)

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
            "worktree_path": "/worktree",
            "base_commit": "abc123",
            "module": "example",
            "paths": "src/example",
            "commands": "pytest",
            "phase_lead": "lead",
            "retry_limit": "10 tries",
        },
    )


BD = cron.cron_collect.Bd
SCOPE = ("-l", "phase-p", "--exclude-label", "anchor", "-n", "0", "--json")


def test_worktree_values_uses_injected_repository_path(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    repo = tmp_path / "installed-repo"
    bead = {"metadata": {"branch": "wave/1"}}
    assert cron.worktree_values(bead, lambda branch: "/wave", cwd=repo) == {
        "beads_repo": str(repo),
        "worktree_path": "/wave",
    }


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

        def command(args, repo, timeout=None):  # atm-bd cron_collect calls
            return json.dumps(read(*args))

        def bd_runner(cmd, **_):  # atm-bd's Bd (bd.py) runs bd through its runner
            return subprocess.CompletedProcess(cmd, 0, json.dumps(read(*cmd)), "")

        real_bd = BD
        cron.cron_collect._command = command
        cron.cron_collect.Bd = lambda cwd=None, **kw: real_bd(
            cwd, **kw, runner=bd_runner
        )
        return read


@pytest.fixture(autouse=True)
def restore_command(monkeypatch):
    monkeypatch.setattr(cron.cron_collect, "_command", cron.cron_collect._command)
    monkeypatch.setattr(cron.cron_collect, "Bd", BD)


@pytest.mark.parametrize("edge", EDGES, ids=lambda edge: edge["id"])
def test_diagram_edges_match_cron(edge, capsys):
    scenario = {**DIAGRAM["baseline"], **edge.get("given", {})}
    work = row(
        "work", blockers=("blocker",) if scenario["ready"] == "not-ready" else ()
    )
    rows = [work]
    parent = scenario["parent"]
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
            {"members": [{"name": "dev", "extra": {}}]}
            if args[1] == "members"
            else tasks
        )

    envelope = {"phase": "p", "team": "t", "caller": {"identity": "lead"}}
    if edge["id"] == "cache.fails":  # Rand 19:09: a failure is visible, never silent
        with pytest.raises(SystemExit) as failed:
            cron.run(envelope, cache.reader(read))
        assert failed.value.code == 1 and not cache.closes
        err = capsys.readouterr().err
        assert (
            err == "CRON_FAILED step=close: RuntimeError('controlled read failure')\n"
        )
        return
    reply = cron.run(envelope, cache.reader(read))
    assignments = [a["request"]["task_id"] for a in reply.get("atm-action", [])]
    if edge["id"] == "phase.other":
        assert reply == {"result": "pass-through"} and not cache.closes
    elif edge["id"] == "parent.empty":
        assert cache.closes == ["parent"]
    elif edge["id"] in ("parent.blocked", "parent.busy", "parent.not-closable"):
        assert not cache.closes
    elif edge["id"] in ("ready.no", "load.cap"):
        assert "work" not in assignments
    else:
        assert "work" in assignments
    if edge["id"] != "cache.fails":
        assert cache.calls[0] == (
            "bd",
            "--readonly",
            "list",
            *SCOPE[:4],
            "--all",
            *SCOPE[4:],
        )
        assert cache.calls[-1] == ("bd", "ready", *SCOPE)


@pytest.mark.parametrize("maximum", [1, 3])
def test_cap_uses_roster_maximum(maximum):
    cache = FakeCache([row(f"work-{i}") for i in range(8)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {"max_tasks": maximum}}]}
            if args[1] == "members"
            else []
        )

    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        cache.reader(read),
    )
    assert len(reply["atm-action"]) == 2 * maximum


def test_scratch_phase_completes_in_controlled_ticks():
    rows = [
        row("sprint", Status.IN_PROGRESS, assignee=None, issue_type="epic"),
        *[row(f"work-{i}", parent="sprint") for i in range(3)],
    ]
    cache = FakeCache(rows)
    completed = []

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {"max_tasks": 1}}]}
            if args[1] == "members"
            else []
        )

    envelope = {"phase": "p", "team": "t", "caller": {"identity": "lead"}}
    for _ in range(4):
        reply = cron.run(envelope, cache.reader(read))
        ids = [a["request"]["task_id"] for a in reply.get("atm-action", [])]
        completed.extend(ids)
        cache.rows = [
            replace(b, status=Status.CLOSED) if b.id in ids else b for b in cache.rows
        ]
        if "sprint" in cache.closes:
            break
    assert completed == ["work-0", "work-1", "work-2"]
    assert cache.closes == ["sprint"]


def test_qa_roster_max_three_allows_six_assignments():
    cache = FakeCache([row(f"qa-{i}", assignee="qa") for i in range(8)])

    def read(*args):
        if args[1] == "members":
            return {"members": [{"name": "qa", "extra": {"max_tasks": 3}}]}
        return []

    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        cache.reader(read),
    )
    assert len(reply["atm-action"]) == 6
    assert all(a["request"]["to"]["agent"] == "qa" for a in reply["atm-action"])


def test_cron_assigns_through_pour_template(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    install_close_templates(tmp_path)
    metadata = {
        "template": "references/dev-assignment.xml.j2",
        "branch": "wave/1",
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

    result = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        fake.reader(read),
        lambda bead: cron.worktree_values(
            bead, {"wave/1": "/wave"}.__getitem__, cwd=tmp_path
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
    assert values["beads_repo"] == str(tmp_path.resolve())
    var_file = tmp_path / "vars.json"
    var_file.write_text(json.dumps(values))
    check = ["sc-compose", "validate", "--file", str(template), "--var-file"]
    check += [str(var_file), "--check-render", "--strict"]
    assert (
        subprocess.run(check, capture_output=True, cwd=ROOT.parent.parent).returncode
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
    assert f"{tmp_path.resolve()}/.claude/references/dev-fixed.md.j2" in rendered
    assert (
        f"{tmp_path.resolve()}/.claude/references/dev-not-reproducible.md.j2"
        in rendered
    )


def test_cron_never_sends_description_as_prompt():
    fake = FakeCache([row("work", template=None)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    result = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        fake.reader(read),
    )
    assert result == {"result": "pass-through"}


# ATM cron.stop contract (atm docs cron.md, fixture reply.stop-false): the reply
# must carry a boolean "stop"; anything else is HOOK.MALFORMED and no tick runs.
def test_cron_stop_reply_is_boolean_stop():
    out = subprocess.run(
        [sys.executable, str(ROOT / "simple_cron.py")],
        input=json.dumps({"hook": "cron.stop"}),
        capture_output=True,
        text=True,
    )
    assert json.loads(out.stdout) == {"stop": False}


@pytest.mark.parametrize(
    "hook,reply",
    [("cron.stop", {"stop": False}), ("cron.tick", None)],
)
def test_cron_script_fallback_reply_shape(tmp_path, hook, reply):
    script = ROOT / "skills/hexide-bd-lite/scripts/cron.py"
    out = subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        input=json.dumps({"hook": hook}),
        capture_output=True,
        text=True,
    )
    assert "PHASE_CONFIG_INVALID step=bootstrap: exec .atm-bd/python" in out.stderr
    if reply is None:  # a failed tick exits non-zero with no reply
        assert out.returncode == 1 and out.stdout == ""
    else:
        assert out.returncode == 0 and json.loads(out.stdout) == reply


def test_non_roster_assignee_and_templateless_bead_are_skipped(capsys):
    cache = FakeCache(
        [row("human", assignee="randlee"), row("bare", template=None), row("work")]
    )

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    reply = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        cache.reader(read),
    )
    assert [a["request"]["task_id"] for a in reply["atm-action"]] == ["work"]
    assert capsys.readouterr().err.splitlines() == [
        "cron skipped bare: no template",
        "cron skipped human: randlee is not on the ATM roster",
    ]


def test_failed_bd_call_names_step_command_and_reason(monkeypatch, capsys):
    def fake_run(args, **kwargs):
        if args[0] == "bd":
            return subprocess.CompletedProcess(args, 1, "", "database locked\n")
        out = {"members": []} if args[1] == "members" else []
        return subprocess.CompletedProcess(args, 0, json.dumps(out), "")

    monkeypatch.setattr(cron.subprocess, "run", fake_run)
    with pytest.raises(SystemExit) as failed:
        cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}})
    assert failed.value.code == 1
    command = "bd --readonly list -l phase-p --exclude-label anchor --all -n 0 --json"
    assert capsys.readouterr().err == (
        f"CRON_FAILED step=close: BdError('bd command failed: {command}: "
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
    monkeypatch.setattr(cron.subprocess, "run", fake_run)
    reply = cron.run({"phase": "p", "team": "t", "caller": {"identity": "lead"}})
    assert timeouts == [28, 19, 10, 1]
    assert reply == {"result": "pass-through"}


def test_cron_holds_assign_when_branch_has_no_worktree(tmp_path, capsys):
    import subprocess

    def git(args, **kwargs):
        listing = "worktree /main\nHEAD a\nbranch refs/heads/develop\n"
        return subprocess.CompletedProcess(args, 0, listing, "")

    metadata = {"template": "references/dev-assignment.xml.j2", "branch": "wave/2"}
    fake = FakeCache([replace(row("work"), metadata=metadata)])

    def read(*args):
        return (
            {"members": [{"name": "dev", "extra": {}}]} if args[1] == "members" else []
        )

    result = cron.run(
        {"phase": "p", "team": "t", "caller": {"identity": "lead"}},
        fake.reader(read),
        lambda bead: cron.worktree_values(
            bead, lambda b: cron.worktree_for(b, runner=git), cwd=tmp_path
        ),
    )
    assert result == {"result": "pass-through"}
    assert capsys.readouterr().err == (
        "cron skipped work: no worktree for branch wave/2; "
        "create it with the sc-git-worktree skill\n"
    )
