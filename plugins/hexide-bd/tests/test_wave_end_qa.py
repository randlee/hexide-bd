"""Controlled wave QA roster selection and role capacity."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from hexide_qa_roster import filing_reviewers, repo_reviewers, select_reviewers


@pytest.mark.parametrize(
    ("wave", "mode", "filers", "expected"),
    [
        (1, "normal", ["filer"], ["req-qa", "arch-qa"]),
        (2, "aggressive", ["filer"], ["req-qa", "arch-qa"]),
        (2, "normal", ["filer-b", "filer-a", "filer-b"], ["filer-a", "filer-b"]),
        (2, "normal", [], []),
    ],
)
def test_wave_roster_selection(wave, mode, filers, expected):
    assert select_reviewers(wave, mode, ["req-qa", "arch-qa"], filers) == expected


def test_repository_roster_and_actual_finding_filers(tmp_path):
    path = tmp_path / ".claude/project/atm-bd-orchestration.yaml"
    path.parent.mkdir(parents=True)
    path.write_text("reviewers_round1: [req-qa, arch-qa]\n")
    assert repo_reviewers(tmp_path) == ["req-qa", "arch-qa"]
    beads = {
        "fix": {
            "labels": ["stage:fix"],
            "metadata": {"wave": 2, "finding_ref": "RQA-001"},
            "dependencies": [{"type": "related", "depends_on_id": "finding"}],
        },
        "finding": {"labels": [], "metadata": {"reviewer": "rust-qa"}},
        "other": {
            "labels": ["stage:fix"],
            "metadata": {"wave": 3},
            "dependencies": [{"type": "related", "depends_on_id": "finding"}],
        },
    }
    assert filing_reviewers(beads, 2, lambda bid, data: data[bid]["metadata"]) == [
        "rust-qa"
    ]


def test_unresolvable_related_finding_is_not_silently_ignored():
    beads = {
        "fix": {
            "labels": ["stage:fix"],
            "metadata": {"wave": 2},
            "dependencies": [{"type": "related", "depends_on_id": "missing"}],
        }
    }
    with pytest.raises(ValueError, match="no resolvable related finding"):
        filing_reviewers(beads, 2, lambda bid, data: data[bid]["metadata"])


def test_filers_follow_wave_parent_not_a_shared_wave_number():
    def item(labels, parent=None, **metadata):
        return {
            "labels": labels,
            "metadata": metadata,
            "dependencies": (
                [{"type": "parent-child", "depends_on_id": parent}] if parent else []
            ),
        }

    beads = {
        "qa": item(["stage:qa"], "arm"),
        "arm": item([], "wave-a"),
        "wave-a": item([]),
        "wave-b": item([]),
        "own": item(["stage:fix"], "wave-a"),
        "other": item(["stage:fix"], "wave-b"),
        "f1": item([], reviewer="own-reviewer"),
        "f2": item([], reviewer="other-reviewer"),
    }
    beads["own"]["dependencies"].append({"type": "related", "depends_on_id": "f1"})
    beads["other"]["dependencies"].append({"type": "related", "depends_on_id": "f2"})
    assert filing_reviewers(beads, 2, lambda *_: {}, "qa") == ["own-reviewer"]


def test_missing_reviewer_is_rejected():
    beads = {
        "fix": {
            "labels": ["stage:fix"],
            "metadata": {"wave": 2},
            "dependencies": [{"type": "related", "depends_on_id": "finding"}],
        },
        "finding": {"labels": ["stage:finding"], "metadata": {}},
    }
    with pytest.raises(ValueError, match="has no reviewer"):
        filing_reviewers(beads, 2, lambda bid, data: data[bid]["metadata"])


def test_hexide_reviewer_finding_resolves_without_label():
    beads = {
        "fix": {
            "labels": ["stage:fix"],
            "metadata": {"wave": 2},
            "dependencies": [{"type": "related", "depends_on_id": "finding"}],
        },
        "finding": {"labels": [], "metadata": {"reviewer": "hexide-bd-reviewer"}},
    }
    assert filing_reviewers(beads, 2, lambda bid, data: data[bid]["metadata"]) == [
        "hexide-bd-reviewer"
    ]


def test_nonfinding_related_beads_do_not_hold_or_enter_roster():
    fix = {
        "labels": ["stage:fix"],
        "metadata": {"wave": 2},
        "dependencies": [{"type": "related", "depends_on_id": "context"}],
    }
    beads = {"fix": fix, "context": {"labels": ["stage:dev"], "metadata": {}}}
    with pytest.raises(ValueError, match="no resolvable related finding"):
        filing_reviewers(beads, 2, lambda bid, data: data[bid]["metadata"])
    beads["finding"] = {
        "labels": ["stage:finding"],
        "metadata": {"reviewer": "hexide-bd-reviewer"},
    }
    fix["dependencies"].append({"type": "related", "depends_on_id": "finding"})
    assert filing_reviewers(beads, 2, lambda bid, data: data[bid]["metadata"]) == [
        "hexide-bd-reviewer"
    ]


def test_quality_assignment_files_findings_and_supplies_hook_report(tmp_path):
    import json
    import shutil
    import subprocess
    import xml.etree.ElementTree as ET

    composer = shutil.which("sc-compose")
    if composer is None:
        pytest.skip("sc-compose is required")
    variables = tmp_path / "vars.json"
    variables.write_text(
        json.dumps(
            {
                "task_id": "qa-1",
                "worktree_path": "/wave",
                "base_commit": "base",
                "frozen_commit": "sha",
                "branch": "wave/1",
                "report_bead": "qa-1",
                "reviewers": [],
                "phase_lead": "lead",
            }
        )
    )
    output = subprocess.run(
        [
            composer,
            "render",
            "--strict",
            "--file",
            str(ROOT / "references/quality-wave-review-assignment.xml.j2"),
            "--var-file",
            str(variables),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    task = ET.fromstring(output)
    filing = task.findtext("steps/step[@id='c']")
    close = task.findtext("steps/step[@id='d']")
    assert "bd create" in filing and "--parent qa-1 -l stage:finding" in filing
    assert "finding-bead.json.j2" not in filing
    assert '"reviewer"' in filing and '"finding_ref"' in filing
    assert "fixed <sha>" in filing and "declined: <reason>" in filing
    assert '"findings":[{"id":' in close and '"findings":[]' in close
    triage = (ROOT / "references/architect-triage-assignment.xml.j2").read_text()
    assert "bd dep add <fix> <finding> -t related" in triage
    assert "bd dep add <sprint> <fix>" in triage
