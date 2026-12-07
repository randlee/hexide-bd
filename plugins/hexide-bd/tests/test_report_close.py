"""Report-bearing beads close only with valid report files and, where listed, a PR holding them."""

import importlib.util
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from test_hexide_close_dispatch import SHA, envelope

ROOT = Path(__file__).parents[1]
spec = importlib.util.spec_from_file_location(
    "report_gate", ROOT / "hexide_report_close.py"
)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
FINDING = {
    "id": "bo-9",
    "severity": "important",
    "location": "crates/core/src/lib.rs:10",
    "summary": "Sideways <dependency> on adapters",
    "net_line_delta": -12,
}
PANEL = {
    "reviewer": "hexide-bd-reviewer senary",
    "mode": "aggressive",
    "scope": ["crates/core"],
    "frozen_head": SHA,
    "crates": [{"crate": "core", "lines": 1200, "limit": 1000}],
    "findings": [FINDING],
    "net_line_delta": -12,
}
ARCHITECT = {
    **PANEL,
    "reviewer": "hexide-bd-architect hex-arch-1",
    "mode": "triage",
    "triage": [
        {"finding": "bo-9", "call": "fix", "fix_bead": "bo-10", "reason": "real"}
    ],
    "overages": [
        dict.fromkeys(
            ("plan_followed", "over_designed", "wrong_layer", "missed_in_plan"), "no"
        )
        | {"crate": "core", "action": "new bead bo-11"}
    ],
    "limit_changes": [{"crate": "core", "from": 1000, "to": 1150, "reason": "parser"}],
    "summary": "Hexide held; one missed item.",
}
SECTIONS = {
    "went_sideways": "Wave 2 grew core.",
    "helped": "Freeze without waiting for CI.",
    "real_issues": "Parser missed in plan.",
    "recommendations": "Plan parsers explicitly.",
    "beads": [{"repo": "../hexide-bd", "ids": ["hxd-1"]}],
}
POST_MORTEM = {**ARCHITECT, "mode": "post-mortem", "post_mortem": SECTIONS}
URL = "https://github.com/o/r/pull/1"


def close(
    tmp_path, meta, files=None, stage="review", pr=None, beads=(), outcome="completed"
):
    """Run the hook entry point with report files on disk and controlled bd/gh/atm replies."""
    repo = tmp_path / "repo"
    (repo / ".atm-bd").mkdir(parents=True, exist_ok=True)
    (repo / ".atm-bd/phase-bo.toml").write_text('external_repo = "."\n')
    reports = tmp_path / "repo-worktrees/hexide-report/phase-bo/site/hexide/phase-bo"
    for name, data in (files or {}).items():
        (reports / name).parent.mkdir(parents=True, exist_ok=True)
        (reports / name).write_text(data if isinstance(data, str) else json.dumps(data))
    labels = [f"stage:{stage}"]
    bead = {"id": "bo-3", "labels": labels, "metadata": {"phase": "bo", **meta}}
    calls = []

    def runner(args, **kwargs):
        calls.append((tuple(args), kwargs.get("cwd")))
        reply = {"bucket_counts": {"unread": 0, "pending_ack": 0}}
        if tuple(args[:2]) == ("bd", "show"):
            reply = (
                [bead]
                if args[2] == "bo-3"
                else [{"id": i} for i in args[2:-1] if i in beads]
            )
        if args[0] == "gh":
            reply = pr
        code = 1 if reply in ([], None) else 0
        return subprocess.CompletedProcess(
            args, code, json.dumps(reply), "no issues found"
        )

    stdin = json.dumps(envelope({"request": outcome}))
    reply = json.loads(gate.close.run(stdin, repo, runner, handler=gate.handle))
    return reply, calls


def refused(reply, text):
    assert reply["result"] == "refused", reply
    assert reply["message"].startswith("REQUEST_INVALID:") and text in reply["message"]


def passed(reply):
    assert reply["result"] == "not-applicable", reply  # stage:review/land: owned flow


def test_valid_review_report_passes_to_the_owned_flow(tmp_path):
    reply, calls = close(
        tmp_path, {"report": "wave-1/r.json"}, {"wave-1/r.json": PANEL}
    )
    passed(reply)
    assert [call[0][:2] for call in calls] == [("bd", "show")]


@pytest.mark.parametrize(
    "files, cause",
    [
        ({}, "wave-1/r.json"),
        ({"wave-1/r.json": "{"}, "wave-1/r.json"),
        (
            {"wave-1/r.json": {k: v for k, v in PANEL.items() if k != "crates"}},
            "lacks crates",
        ),
        (
            {"wave-1/r.json": {**PANEL, "frozen_head": "abc"}},
            "frozen_head is too short",
        ),
        (
            {"wave-1/r.json": {**PANEL, "findings": [{**FINDING, "severity": "huge"}]}},
            "severity is not one of",
        ),
    ],
)
def test_missing_or_invalid_report_refuses(tmp_path, files, cause):
    refused(close(tmp_path, {"report": "wave-1/r.json"}, files)[0], cause)


def test_triage_needs_architect_fields_and_summary(tmp_path):
    requires = ["triage", "overages", "limit_changes", "summary"]
    meta = {"report": "wave-1/architect.json", "report_requires": requires}
    refused(close(tmp_path, meta, {"wave-1/architect.json": PANEL})[0], "triage")
    blank = {**ARCHITECT, "summary": ""}
    refused(
        close(tmp_path, meta, {"wave-1/architect.json": blank})[0],
        "summary is too short",
    )
    passed(close(tmp_path, meta, {"wave-1/architect.json": ARCHITECT})[0])


def test_report_dir_comes_from_hexide_config(tmp_path):
    (tmp_path / "repo/.hexide").mkdir(parents=True)
    (tmp_path / "repo/.hexide/config.toml").write_text('report_dir = "docs/reports"\n')
    target = tmp_path / "repo-worktrees/hexide-report/phase-bo/docs/reports/phase-bo"
    target.mkdir(parents=True)
    (target / "r.json").write_text(json.dumps(PANEL))
    passed(close(tmp_path, {"report": "r.json"})[0])


def test_quality_review_is_gated_before_the_qa_flow(tmp_path):
    reply, calls = close(tmp_path, {"report": "wave-1/q.json"}, stage="qa")
    refused(reply, "q.json")
    assert len(calls) == 1


def test_refused_close_is_not_gated(tmp_path):
    passed(close(tmp_path, {"report": "wave-1/r.json"}, outcome="refused")[0])


WAVE = {"wave-1/architect.json": ARCHITECT, "hexide-wave-1-report.html": "<html/>"}


def in_pr(*names, state="OPEN"):
    return {
        "state": state,
        "files": [{"path": f"site/hexide/phase-bo/{n}"} for n in names],
    }


@pytest.mark.parametrize(
    "meta, files, pr, cause",
    [
        ({}, WAVE, in_pr(*WAVE), "pr_url"),
        (
            {"pr_url": URL},
            WAVE,
            in_pr("wave-1/architect.json"),
            "hexide-wave-1-report.html",
        ),
        ({"pr_url": URL}, WAVE, in_pr(*WAVE, state="CLOSED"), "closed"),
        (
            {"pr_url": URL},
            {**WAVE, "wave-1/architect.json": PANEL | {"mode": "x"}},
            in_pr(*WAVE),
            "mode",
        ),
    ],
)
def test_wave_report_refuses_without_valid_files_in_the_pr(
    tmp_path, meta, files, pr, cause
):
    reply, calls = close(tmp_path, {"report_pr": list(WAVE), **meta}, files, "land", pr)
    refused(reply, cause)
    assert meta or not any(call[0][0] == "gh" for call in calls)


def test_wave_report_with_every_valid_file_in_the_pr_passes(tmp_path):
    reply, calls = close(
        tmp_path, {"report_pr": list(WAVE), "pr_url": URL}, WAVE, "land", in_pr(*WAVE)
    )
    passed(reply)
    assert (("gh", "pr", "view", URL, "--json", "files,state")) in [c[0] for c in calls]


PM_META = {
    "report": "post-mortem.json",
    "report_requires": ["post_mortem", "summary"],
    "report_files": ["wave-1/architect.json"],
    "report_pr": ["post-mortem.json", "index.html"],
    "pr_url": URL,
}
PM_FILES = {**WAVE, "post-mortem.json": POST_MORTEM, "index.html": "<html/>"}
PM_PR = in_pr("post-mortem.json", "index.html")


def test_post_mortem_passes_and_reads_beads_in_their_repo(tmp_path):
    reply, calls = close(tmp_path, PM_META, PM_FILES, pr=PM_PR, beads={"hxd-1"})
    passed(reply)
    shows = [c for c in calls if c[0][:3] == ("bd", "show", "hxd-1")]
    assert [c[1] for c in shows] == [tmp_path / "repo/../hexide-bd"]


@pytest.mark.parametrize(
    "files, beads, cause",
    [
        (
            {
                "post-mortem.json": {
                    **POST_MORTEM,
                    "post_mortem": {**SECTIONS, "helped": " "},
                }
            },
            {"hxd-1"},
            "helped is too short",
        ),
        ({}, (), "hxd-1"),
        ({"wave-1/architect.json": "{"}, {"hxd-1"}, "wave-1/architect.json"),
    ],
)
def test_post_mortem_refuses_empty_sections_lost_beads_or_missing_waves(
    tmp_path, files, beads, cause
):
    reply, _ = close(tmp_path, PM_META, {**PM_FILES, **files}, pr=PM_PR, beads=beads)
    refused(reply, cause)


@pytest.mark.skipif(
    not (shutil.which("sc-compose") and shutil.which("jq")),
    reason="sc-compose and jq are required",
)
def test_render_wraps_one_xhtml_panel_per_json_in_argument_order(tmp_path):
    for name, data in {
        "wave-1/hexide_wave_review_1.json": PANEL,
        "wave-1/architect.json": ARCHITECT,
        "post-mortem.json": POST_MORTEM,
    }.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(json.dumps(data))
    script = str(ROOT / "references/hexide-report-render.sh")

    def render(out, *sources):
        subprocess.run(
            ["sh", script, out, "phase-bo report", *sources], cwd=tmp_path, check=True
        )
        page = (tmp_path / out).read_text()
        panels = page.split('<section xmlns="http://www.w3.org/1999/xhtml"')[1:]
        sections = [
            '<section xmlns="http://www.w3.org/1999/xhtml"'
            + p.split("</section>")[0]
            + "</section>"
            for p in panels
        ]
        return page, [
            ET.tostring(ET.fromstring(section), encoding="unicode")
            for section in sections
        ]

    wave, panels = render(
        "hexide-wave-1-report.html",
        "wave-1/hexide_wave_review_1.json",
        "wave-1/architect.json",
    )
    assert "hexide-bd-reviewer" in panels[0] and "hex-arch-1" in panels[-1]
    assert (
        "Sideways &lt;dependency&gt;" in wave
        and 'status-fail">1000<' in wave
        and "1000 → 1150" in wave
    )
    index, panels = render("index.html", "wave-1/architect.json", "post-mortem.json")
    assert len(panels) == 2 and 'href="hexide-wave-1-report.html"' in index
    assert "Plan parsers explicitly." in index
    assert not (tmp_path / ".sc-compose").exists()
