"""ANC-143/145: hexide-phase-collect.py reads only the phase's beads from a large shared database."""

import hashlib
import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "references" / "hexide-phase-collect.py"

FAKE_BD = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import json, os, sys
    a = sys.argv[1:]
    with open(os.environ["BD_LOG"], "a") as f:
        f.write(json.dumps(a) + "\\n")
    db = json.load(open(os.environ["BD_DB"]))
    if a[:2] == ["--readonly", "list"]:
        label = a[a.index("-l") + 1]
        print(json.dumps([b for b in db if label in b["labels"]]))
    elif a[0] == "sql":
        print("[]")
    else:
        sys.exit("unexpected bd call: " + " ".join(a))
    """
)


def fake_phase_report(tmp_path, env):
    """Keep the upstream boundary deterministic and record its inputs."""
    shim = tmp_path / "shim"
    shim.mkdir(exist_ok=True)
    (shim / "sitecustomize.py").write_text(
        "import json, os\n"
        "from pathlib import Path\n"
        "from atm_bd import phase_report, phase_report_layout\n"
        "def collect(beads, team, phase, root):\n"
        "    Path(os.environ['PHASE_REPORT_CALL']).write_text(json.dumps([str(beads), team, phase, root]))\n"
        "    return {'team': team, 'phase': phase, 'root': root}\n"
        "def render(source, output):\n"
        "    Path(output).write_text('upstream phase report')\n"
        "phase_report.collect = collect\n"
        "phase_report_layout.render = render\n"
    )
    env["PYTHONPATH"] = str(shim) + os.pathsep + env.get("PYTHONPATH", "")
    env["PHASE_REPORT_CALL"] = str(tmp_path / "phase-report-call.json")
    return env


def test_reads_only_phase_beads(tmp_path):
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / ".atm-bd").mkdir()
    (repo / ".atm-bd/phase-h.toml").write_text(
        'root = "run-phase-h"\nteam = "team-h"\nphase = "h"\n'
    )
    (repo / ".atm.toml").write_text('[atm]\ndefault_team = "team-h"\n')
    (repo / "docs" / "plan.toml").write_text('[beads]\nwaves = ["w1"]\n')
    for c in (
        ["init", "-q"],
        ["add", "."],
        ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
    ):
        subprocess.run(["git", *c], cwd=repo, check=True)
    phase = [
        {"id": i, "parent": p, "labels": ["phase-h"], "status": "closed"}
        for i, p in (
            ("run-phase-h", None),
            ("w1", "run-phase-h"),
            ("w1.a", "w1"),
            ("w1.a.b", "w1.a"),
        )
    ]
    # The shared database: 10k closed beads of other phases.
    other = [
        {
            "id": f"x{n}",
            "parent": None,
            "labels": [f"phase-o{n % 7}"],
            "status": "closed",
        }
        for n in range(10000)
    ]
    (tmp_path / "db.json").write_text(json.dumps(phase + other))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "bd").write_text(FAKE_BD)
    (bin_ / "bd").chmod(0o755)
    log = tmp_path / "bd.log"
    env = {
        **os.environ,
        "PATH": f"{bin_}:{os.environ['PATH']}",
        "BD_LOG": str(log),
        "BD_DB": str(tmp_path / "db.json"),
    }
    fake_phase_report(tmp_path, env)
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--repo",
            str(repo),
            "--beads",
            str(tmp_path),
            "--phase",
            "h",
            "--plan",
            "docs/plan.toml",
            "--intent",
            "docs/plan.toml",
            "--points",
            "final:HEAD",
            "--out",
            str(tmp_path / "p.json"),
        ],
        check=False,
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert calls[0] == [
        "--readonly",
        "list",
        "-l",
        "phase-h",
        "--exclude-label",
        "anchor",
        "--all",
        "-n",
        "0",
        "--json",
    ]
    assert [c for c in calls if "list" in c] == calls[:1]
    sql = [c for c in calls if c[0] == "sql"]
    assert len(sql) == 1
    assert "where id in ('run-phase-h','w1','w1.a','w1.a.b')" in sql[0][1]


def collector_fixture(tmp_path, with_lint=False):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / ".atm-bd").mkdir()
    (repo / ".atm-bd/phase-h.toml").write_text(
        'root = "run-phase-h"\nteam = "team-h"\nphase = "h"\n'
    )
    (repo / ".atm.toml").write_text('[atm]\ndefault_team = "team-h"\n')
    (repo / "plan.toml").write_text('[beads]\nwaves = ["w1"]\n')
    if with_lint:
        (repo / "sc-lint.toml").write_text("")
        (repo / "Cargo.toml").write_text("[workspace]\nmembers = []\n")
    for args in (
        ["init", "-q"],
        ["add", "."],
        ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "fixture"],
    ):
        subprocess.run(["git", *args], cwd=repo, check=True)
    phase = [
        {
            "id": "w1",
            "parent": None,
            "labels": ["phase-h"],
            "status": "closed",
            "assignee": "dev",
            "started_at": "2026-01-01T00:00:00Z",
            "closed_at": "2026-01-01T01:00:00Z",
        }
    ]
    (tmp_path / "db.json").write_text(json.dumps(phase))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    bd = bin_ / "bd"
    bd.write_text(FAKE_BD)
    bd.chmod(0o755)
    lint = bin_ / "sc-lint"
    lint.write_text('#!/bin/sh\necho "controlled sc-lint failure" >&2\nexit 1\n')
    lint.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{bin_}:{os.environ['PATH']}",
        "BD_LOG": str(tmp_path / "bd.log"),
        "BD_DB": str(tmp_path / "db.json"),
    }
    cmd = [
        sys.executable,
        str(SCRIPT),
        "--repo",
        str(repo),
        "--beads",
        str(tmp_path),
        "--phase",
        "h",
        "--plan",
        "plan.toml",
        "--intent",
        "missing.md",
        "--points",
        f"test-{hashlib.sha256(str(tmp_path).encode()).hexdigest()[:16]}:HEAD",
        "--out",
        str(tmp_path / "phase.json"),
    ]
    return repo, fake_phase_report(tmp_path, env), cmd


def test_phase_plan_with_string_reduce_numbered_intent_and_no_phase_file(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / ".atm-bd/phase-h.toml").unlink()
    (repo / "plan.toml").write_text('phase = "h"\nreduce = ["plugins/hexide-bd"]\n')
    (repo / "intent.md").write_text(
        '# intent\n\n1. "First deliverable"\n2. "Second deliverable"\n'
    )
    db = json.loads((tmp_path / "db.json").read_text())
    db[0]["parent"] = "run-phase-h"
    db.append(
        {
            "id": "run-phase-h",
            "parent": None,
            "labels": ["phase-h"],
            "issue_type": "epic",
        }
    )
    (tmp_path / "db.json").write_text(json.dumps(db))
    cmd[cmd.index("missing.md")] = "intent.md"
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert [(r["id"], r["what"]) for r in report["deliverables"]] == [
        ("1", '"First deliverable"'),
        ("2", '"Second deliverable"'),
    ]
    assert json.loads((tmp_path / "phase-report-call.json").read_text())[1:] == [
        "team-h",
        "h",
        "run-phase-h",
    ]
    assert (tmp_path / "phase-report.html").read_text() == "upstream phase report"


def test_string_reduce_entries_are_accepted(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / "plan.toml").write_text(
        'reduce = ["plugins/hexide-bd"]\n[beads]\nwaves = ["w1"]\n'
    )
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )


def test_numbered_intent_items_are_deliverables(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / "intent.md").write_text('1. "First deliverable"\n2. "Second deliverable"\n')
    cmd[cmd.index("missing.md")] = "intent.md"
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert [r["id"] for r in report["deliverables"]] == ["1", "2"]


def test_git_failure_stops_collection(tmp_path):
    _repo, env, cmd = collector_fixture(tmp_path)
    git = tmp_path / "bin/git"
    git.write_text('#!/bin/sh\necho "controlled git failure" >&2\nexit 1\n')
    git.chmod(0o755)
    result = subprocess.run(
        cmd, check=False, cwd=tmp_path, env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "controlled git failure" in result.stderr
    assert not (tmp_path / "phase.json").exists()


def test_deliverable_id_is_not_restricted_to_h_numbers(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / "plan.toml").write_text(
        '[beads]\nwaves = ["w1"]\n[[waves]]\nn = 1\ndeliverables = ["REQ-A"]\n'
    )
    (repo / "intent.md").write_text("| REQ-A | Ship reports | owner | done |\n")
    cmd[cmd.index("missing.md")] = "intent.md"
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["deliverables"] == [
        {"id": "REQ-A", "what": "Ship reports", "wave": 1, "status": ""}
    ]


def test_blocked_time_keeps_interval_rounding_and_excludes_findings(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / "plan.toml").write_text('[beads]\nwaves = ["w1"]\n[[waves]]\nn = 1\n')
    db = json.loads((tmp_path / "db.json").read_text())
    db.append({"id": "w1.f", "parent": "w1", "labels": ["phase-h", "stage:finding"]})
    (tmp_path / "db.json").write_text(json.dumps(db))
    rows = [
        {
            "id": bead,
            "status": "blocked",
            "assignee": "dev",
            "f": "2026-01-01T00:00:00Z",
            "l": "2026-01-01T00:06:00Z",
        }
        for bead in ("w1", "w1", "w1.f")
    ]
    bd = tmp_path / "bin/bd"
    bd.write_text(
        FAKE_BD.replace('print("[]")', f"print({json.dumps(json.dumps(rows))})")
    )
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["waves"][0]["blocked_h"] == 0.2


def test_report_without_sc_lint_has_no_crate_sizes(tmp_path):
    _repo, env, cmd = collector_fixture(tmp_path)
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["crates"] == []
    assert not any(
        key in report["headline"] for key in ("prod_base", "prod_final", "prod_delta")
    )
    assert report["totals"] == []
    assert "findings" not in report["headline"] and "fixed" not in report["headline"]
    variables = tmp_path / "render-vars.json"
    variables.write_text(
        json.dumps(
            {"title": "Phase report", "rows": [], "sections": [], "phase": report}
        )
    )
    rendered = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(SCRIPT.parent / "hexide-wave-report.html.j2"),
            "--var-file",
            str(variables),
        ],
        cwd=SCRIPT.parents[3],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "Phase h: what got done" in rendered
    assert "Crate size (sc-lint production lines)" not in rendered
    assert "production lines (" not in rendered
    assert "findings fixed, in" not in rendered
    assert "Repeat findings" not in rendered


def test_sc_lint_failure_cleans_up_worktree(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path, with_lint=True)
    result = subprocess.run(
        cmd, check=False, cwd=tmp_path, env=env, capture_output=True, text=True
    )
    assert result.returncode != 0 and "controlled sc-lint failure" in result.stderr
    worktrees = subprocess.check_output(
        ["git", "worktree", "list", "--porcelain"], cwd=repo, text=True
    )
    assert (
        len([line for line in worktrees.splitlines() if line.startswith("worktree ")])
        == 1
    )


def test_report_keeps_measured_sc_lint_sizes(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path, with_lint=True)
    lint = tmp_path / "bin/sc-lint"
    lint.write_text(
        '#!/bin/sh\nprintf \'%s\\n\' \'{"data":{"crate_totals":[{"crate":"core","prod":42}]}}\'\n'
    )
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["totals"] == [42]
    assert report["crates"][0]["sizes"] == [42]
    assert report["headline"]["prod_final"] == 42
    worktrees = subprocess.check_output(
        ["git", "worktree", "list", "--porcelain"], cwd=repo, text=True
    )
    assert (
        len([line for line in worktrees.splitlines() if line.startswith("worktree ")])
        == 1
    )


def test_report_renderer_accepts_zero_panels(tmp_path):
    _repo, env, cmd = collector_fixture(tmp_path)
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    render = SCRIPT.parent / "hexide-report-render.py"
    result = subprocess.run(
        [sys.executable, str(render), "index.html", "Phase h report"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "panel-*.xhtml" not in result.stderr
    page = (tmp_path / "index.html").read_text()
    assert "Phase h: what got done" in page
    assert "Phase h report" in page
    assert "Crate size (sc-lint production lines)" not in page
    assert 'href="decision-log.md"' not in page


def test_non_row_notes_are_rendered(tmp_path):
    _repo, env, cmd = collector_fixture(tmp_path)
    notes = tmp_path / "notes.json"
    notes.write_text(
        json.dumps(
            {
                "wave_reports": "Unavailable: no wave reports.",
                "qa": "QA bead hxd-example",
            }
        )
    )
    subprocess.run(
        cmd + ["--notes", str(notes)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT.parent / "hexide-report-render.py"),
            "index.html",
            "Phase h report",
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    page = (tmp_path / "index.html").read_text()
    assert "Unavailable: no wave reports." in page
    assert "QA bead hxd-example" in page


def test_headline_counts_match_reviewer_signal(tmp_path):
    _repo, env, cmd = collector_fixture(tmp_path)
    wave = tmp_path / "wave-1"
    wave.mkdir()
    (wave / "hexide_wave_review_1.json").write_text(
        json.dumps(
            {
                "findings": [
                    {"id": "finding-1", "outcome": "fixed abc123"},
                    {"id": "finding-2", "outcome": "declined"},
                ]
            }
        )
    )
    (wave / "quality_wave_review.json").write_text(
        json.dumps({"findings": [{"id": "finding-3", "outcome": "fixed def456"}]})
    )
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert (
        report["headline"]["findings"]
        == sum(row["findings"] for row in report["reviewers"])
        == 3
    )
    assert (
        report["headline"]["fixed"]
        == sum(row["fixed"] for row in report["reviewers"])
        == 2
    )


def test_collector_includes_non_run_phase_root(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / ".atm-bd/phase-h.toml").write_text('root = "hxd-phase-h"\n')
    db = json.loads((tmp_path / "db.json").read_text())
    db.extend(
        [
            {
                "id": "hxd-phase-h",
                "parent": None,
                "labels": ["phase-h"],
                "status": "closed",
            },
            {
                "id": "hxd-phase-h.direct",
                "parent": "hxd-phase-h",
                "labels": ["phase-h"],
                "status": "closed",
            },
        ]
    )
    (tmp_path / "db.json").write_text(json.dumps(db))
    subprocess.run(
        cmd, cwd=tmp_path, env=env, capture_output=True, text=True, check=True
    )
    calls = [
        json.loads(line) for line in (tmp_path / "bd.log").read_text().splitlines()
    ]
    query = next(call[1] for call in calls if call[0] == "sql")
    assert "'hxd-phase-h'" in query and "'hxd-phase-h.direct'" in query


def test_missing_phase_root_fails(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / ".atm-bd/phase-h.toml").unlink()
    result = subprocess.run(
        cmd, check=False, cwd=tmp_path, env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "cannot determine phase root" in result.stderr


def test_ambiguous_phase_roots_fail(tmp_path):
    repo, env, cmd = collector_fixture(tmp_path)
    (repo / ".atm-bd/phase-h.toml").unlink()
    db = json.loads((tmp_path / "db.json").read_text())
    db.extend(
        {"id": root, "labels": ["phase-h"], "issue_type": "epic"}
        for root in ("run-phase-h", "hxd-phase-h")
    )
    (tmp_path / "db.json").write_text(json.dumps(db))
    result = subprocess.run(
        cmd, check=False, cwd=tmp_path, env=env, capture_output=True, text=True
    )
    assert result.returncode != 0
    assert "cannot determine phase root" in result.stderr
    assert "run-phase-h" in result.stderr and "hxd-phase-h" in result.stderr


def controlled_collector(
    tmp_path, monkeypatch, *, beads=None, timeout=None, snapshots=None, history=None
):
    """Run collection against fixed reads, including git failures and timeouts."""
    import runpy

    from atm_bd import bd, phase_report, phase_report_layout

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "plan.toml").write_text('[beads]\nroot="phase-h"\nwaves=["w1"]\n')
    (repo / "intent.md").write_text("")
    (repo / ".atm.toml").write_text('[core]\ndefault_team = "team-h"\n')
    monkeypatch.setattr(
        phase_report, "collect", lambda *args: {"phase": args[2], "root": args[3]}
    )
    monkeypatch.setattr(
        phase_report_layout,
        "render",
        lambda source, output: Path(output).write_text("upstream phase report"),
    )
    records = (
        beads
        if beads is not None
        else [
            {
                "id": "w1",
                "parent": "phase-h",
                "assignee": "dev",
                "status": "closed",
                "started_at": "2026-01-01T00:00:00Z",
                "closed_at": "2026-01-01T01:00:00Z",
                "history": [],
            }
        ]
    )
    monkeypatch.setattr(
        phase_report, "load_beads", lambda *args: {r["id"]: r for r in records}
    )
    monkeypatch.setattr(bd.Bd, "history", lambda *args: [])
    monkeypatch.setattr(bd, "apply_status_history", lambda *args: None)
    calls, worktrees = [], {}

    def run(args, **kwargs):
        calls.append((args, kwargs))
        if args[0] == timeout:
            raise subprocess.TimeoutExpired(args, kwargs.get("timeout"))
        if args[0] == "sc-lint":
            totals = (snapshots or {}).get(worktrees.get(Path(kwargs["cwd"])), {})
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps(
                    {
                        "data": {
                            "crate_totals": [
                                {"crate": key, "prod": value}
                                for key, value in totals.items()
                            ]
                        }
                    }
                ),
                "",
            )
        if args[1] == "blame":
            path = args[-1]
            bad = path == "missing.rs" or args[4] == "99,99"
            return subprocess.CompletedProcess(
                args,
                128 if bad else 0,
                "" if bad else "a" * 40,
                "invalid location" if bad else "",
            )
        if args[1] == "ls-tree":
            output = args[-1] if timeout == "sc-lint" or snapshots is not None else ""
        elif args[1:3] == ("worktree", "add"):
            Path(args[-2]).mkdir()
            worktrees[Path(args[-2])] = args[-1]
            output = ""
        elif history and args[1] == "log":
            if "--numstat" in args:
                output = (
                    "@phase-42: production change\n100\t0\tcrates/core/src/lib.rs\n"
                )
            elif "--format=%H%x09%P%x09%s" in args:
                output = f"{'b' * 40}\t{'a' * 40}\tphase-42: production change\n"
            else:
                output = "phase-42: production change"
        else:
            output = "a" * 40 if args[1] == "rev-parse" else ""
            if (
                history
                and args[1] == "rev-parse"
                and "origin/integrate/phase-h" in args
            ):
                output = "b" * 40
        return subprocess.CompletedProcess(args, 0, output, "")

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            str(SCRIPT),
            "--repo",
            str(repo),
            "--beads",
            str(tmp_path),
            "--phase",
            "h",
            "--plan",
            "plan.toml",
            "--intent",
            "intent.md",
            "--base",
            "HEAD",
        ],
    )
    return lambda: runpy.run_path(str(SCRIPT), run_name="__main__"), calls


def test_cancelled_phase_without_timed_beads_has_empty_gantt(tmp_path, monkeypatch):
    collect, _ = controlled_collector(tmp_path, monkeypatch, beads=[])
    collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert "gantt" not in report
    assert "phase_report" not in report
    assert not (tmp_path / "phase-report.html").exists()
    assert not {"start", "end", "wall_h"} & report.keys()


@pytest.mark.parametrize("panel_outcome", [{}, {"outcome": "open"}])
def test_finding_uses_live_bead_outcome(tmp_path, monkeypatch, panel_outcome):
    collect, _ = controlled_collector(
        tmp_path,
        monkeypatch,
        beads=[
            {"id": "w1", "history": []},
            {
                "id": "finding-4",
                "parent": "w1",
                "labels": ["stage:fix"],
                "status": "closed",
                "close_reason": "fixed 3de7a70",
                "history": [],
            },
        ],
    )
    wave = tmp_path / "wave-1"
    wave.mkdir()
    (wave / "quality_wave_review.json").write_text(
        json.dumps(
            {
                "frozen_head": "a" * 40,
                "findings": [
                    {"id": "finding-4", "location": "module.rs:1", **panel_outcome}
                ],
            }
        )
    )
    collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["headline"]["findings"] == report["headline"]["fixed"] == 1


@pytest.mark.parametrize("parent", ["unlabelled-molecule", None])
def test_phase_fix_with_unknown_wave_keeps_time_and_count(
    tmp_path, monkeypatch, parent
):
    collect, _ = controlled_collector(
        tmp_path,
        monkeypatch,
        beads=[
            {
                "id": "phase-h.fix",
                "parent": parent,
                "labels": ["phase-h", "stage:fix"],
                "status": "closed",
                "assignee": "dev",
                "started_at": "2026-01-01T00:00:00Z",
                "closed_at": "2026-01-01T01:00:00Z",
                "history": [],
            }
        ],
    )
    namespace = collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["headline"]["fix_beads"] == 1
    assert report["headline"]["dev_hours"] == 1.0
    assert [(bar["bead"], bar["wave"]) for bar in namespace["bars"]] == [
        ("phase-h.fix", 0)
    ]
    assert report["agents"] == [{"agent": "dev", "dev_h": 1.0}]


def test_unavailable_history_keeps_timestamp_bars_and_reports_gap(
    tmp_path, monkeypatch
):
    from atm_bd import bd, phase_report

    apply_history, native_collect = bd.apply_status_history, phase_report.collect
    collect, _ = controlled_collector(
        tmp_path,
        monkeypatch,
        beads=[
            {
                "id": "phase-h",
                "issue_type": "epic",
                "labels": ["stage:phase"],
                "history": [],
            },
            {
                "id": "w1",
                "parent": "phase-h",
                "labels": ["stage:dev"],
                "assignee": "dev",
                "started_at": "2026-01-01T00:00:00Z",
                "closed_at": "2026-01-01T01:00:00Z",
                "history": [],
            },
        ],
    )
    monkeypatch.setattr(phase_report, "collect", native_collect)
    history_calls = []

    def unavailable(self, ids):
        assert ids == ["phase-h", "w1"]
        history_calls.append(ids)
        raise bd.BdError("controlled history failure")

    monkeypatch.setattr(bd.Bd, "history", unavailable)
    monkeypatch.setattr(bd, "apply_status_history", apply_history)
    collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["headline"]["history"] == "unavailable: controlled history failure"
    assert report["phase_report"] == "unavailable: controlled history failure"
    assert len(history_calls) == 2
    assert report["headline"]["dev_hours"] == 1.0
    assert report["agents"] == [{"agent": "dev", "dev_h": 1.0}]
    assert "2026-01-01 00:00 UTC" == report["start"]
    values = tmp_path / "render-vars.json"
    values.write_text(
        json.dumps({"title": "Phase", "rows": [], "sections": [], "phase": report})
    )
    monkeypatch.undo()
    result = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(SCRIPT.parent / "hexide-wave-report.html.j2"),
            "--var-file",
            str(values),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "history unavailable: blocked hours omitted" in result.stdout
    assert "Phase report unavailable: controlled history failure" in result.stdout
    assert 'href="unavailable:' not in result.stdout
    report["phase_report"] = "phase-report.html"
    values.write_text(
        json.dumps({"title": "Phase", "rows": [], "sections": [], "phase": report})
    )
    normal = subprocess.run(result.args, check=True, capture_output=True, text=True)
    assert '<a href="phase-report.html">Phase timeline and report</a>' in normal.stdout


def test_wave_reports_and_repeats_follow_numeric_wave_order(tmp_path, monkeypatch):
    collect, _ = controlled_collector(tmp_path, monkeypatch)
    for number in (10, 2, 9):
        wave = tmp_path / f"wave-{number}"
        wave.mkdir()
        (wave / "quality_wave_review.json").write_text(
            json.dumps(
                {
                    "frozen_head": "a" * 40,
                    "findings": [{"id": f"f-{number}", "location": "src/a.rs:1"}],
                }
            )
        )
    collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["points"] == ["base", "w2", "w9", "w10", "final"]
    assert [(r["first"], r["again"]) for r in report["repeats"]] == [
        ("wave 2 f-2", "wave 9 f-9"),
        ("wave 2 f-2", "wave 10 f-10"),
        ("wave 9 f-9", "wave 10 f-10"),
    ]


@pytest.mark.parametrize("location", ["missing.rs:1", "src/a.rs:99"])
def test_unresolved_finding_location_is_counted_not_fatal(
    tmp_path, monkeypatch, location
):
    collect, calls = controlled_collector(tmp_path, monkeypatch)
    wave = tmp_path / "wave-1"
    wave.mkdir()
    (wave / "quality_wave_review.json").write_text(
        json.dumps(
            {"frozen_head": "a" * 40, "findings": [{"id": "f-1", "location": location}]}
        )
    )
    collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["verify"]["unresolved location"] == 1
    assert any(args[1] == "blame" for args, _ in calls)


@pytest.mark.parametrize("command", ["git", "sc-lint"])
def test_collector_timeout_is_bounded_and_names_command(tmp_path, monkeypatch, command):
    collect, calls = controlled_collector(tmp_path, monkeypatch, timeout=command)
    with pytest.raises(SystemExit, match=f"{command}.*timed out"):
        collect()
    assert all(kwargs["timeout"] == 1800 for _, kwargs in calls)
    assert not (tmp_path / "phase.json").exists()


def test_cancelled_phase_summary_renders_without_invented_duration(
    tmp_path, monkeypatch
):
    with monkeypatch.context() as controlled:
        collect, _ = controlled_collector(tmp_path, controlled, beads=[])
        collect()
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT.parent / "hexide-report-render.py"),
            str(tmp_path / "index.html"),
            "Cancelled phase",
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    page = (tmp_path / "index.html").read_text()
    assert "Cancelled phase" in page
    assert "wall time" not in page


def test_growth_attribution_uses_production_snapshots_not_raw_diff(
    tmp_path, monkeypatch
):
    beads = [
        {"id": "w1", "history": []},
        {"id": "phase-42", "parent": "w1", "title": "Production change", "history": []},
    ]
    collect, calls = controlled_collector(
        tmp_path,
        monkeypatch,
        beads=beads,
        history=True,
        snapshots={"a" * 40: {"core": 10}, "b" * 40: {"core": 11}},
    )
    monkeypatch.setattr(sys, "argv", [*sys.argv[:-1], "a" * 40])
    collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["growth"] == [
        {
            "crate": "core",
            "delta": 1,
            "top_growth": "phase-42 (+1)",
            "top_title": "Production change",
        }
    ]
    assert not any("--numstat" in args for args, _ in calls)
    assert sum(args[0] == "sc-lint" for args, _ in calls) == 2


def test_deliverable_formats_use_the_same_wave_and_markup_rules(tmp_path, monkeypatch):
    collect, _ = controlled_collector(tmp_path, monkeypatch)
    (tmp_path / "repo/plan.toml").write_text(
        '[beads]\nroot="phase-h"\nwaves=["w1"]\n[[waves]]\nn=2\ndeliverables=["1","H2"]\n'
    )
    (tmp_path / "repo/intent.md").write_text(
        "1. **First**\n| H2 | `Second` | owner | done |\n"
    )
    collect()
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["deliverables"] == [
        {"id": "1", "what": "First", "wave": 2, "status": ""},
        {"id": "H2", "what": "Second", "wave": 2, "status": ""},
    ]


def test_triage_report_uses_actual_finding_outcomes(tmp_path, monkeypatch):
    import runpy

    report = tmp_path / "report.json"
    report.write_text(
        json.dumps(
            {
                "reviewer": "reviewer",
                "findings": [
                    {"id": "hxd-phase-d.81", "outcome": "open"},
                    {"id": "hxd-phase-d.84", "outcome": "fixed 9d14d47"},
                    {"id": "hxd-phase-d.89", "outcome": "declined"},
                    {"id": "hxd-phase-d.21"},
                ],
                "triage": [
                    {
                        "call": "fix",
                        "finding": "hxd-phase-d.21",
                        "reason": "accepted: defect",
                        "fix_bead": "hxd-phase-d.wave3t1-findings_parent_docs",
                    },
                    {
                        "call": "fix",
                        "finding": "hxd-phase-d.81",
                        "reason": "defect",
                        "fix_bead": "hxd-ulk9",
                    },
                    {
                        "call": "fix",
                        "finding": "hxd-phase-d.84",
                        "reason": "fixed outside the wave",
                        "fix_bead": "",
                    },
                    {
                        "call": "declined",
                        "finding": "hxd-phase-d.89",
                        "reason": "not a defect",
                        "fix_bead": "",
                    },
                ],
                "net_line_delta": 0,
                "crates": [],
            }
        )
    )
    pages = []

    def render(args, **kwargs):
        data = json.loads(Path(args[args.index("--var-file") + 1]).read_text())
        pages.append(data)
        Path(args[args.index("--output") + 1]).write_text("rendered")

    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    monkeypatch.setattr(subprocess, "run", render)
    namespace = runpy.run_path(str(SCRIPT.parent / "hexide-report-render.py"))
    assert namespace["main"]([str(tmp_path / "wave.html"), "Wave", str(report)]) == 0
    assert pages[-1]["rows"][0]["outcome"] == {
        "open": 1,
        "fixed": 1,
        "declined": 1,
        "not recorded": 1,
    }
