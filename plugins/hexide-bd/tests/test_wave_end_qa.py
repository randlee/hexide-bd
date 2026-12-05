"""Controlled wave QA roster selection and role capacity."""

import importlib.util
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
            "metadata": {"wave": 2, "finding_ref": "finding"},
        },
        "finding": {"labels": ["stage:finding"], "metadata": {"reviewer": "rust-qa"}},
        "other": {
            "labels": ["stage:fix"],
            "metadata": {"wave": 3, "finding_ref": "finding"},
        },
    }
    assert filing_reviewers(beads, 2, lambda bid, data: data[bid]["metadata"]) == [
        "rust-qa"
    ]


def test_unknown_finding_ref_is_not_silently_ignored():
    beads = {
        "fix": {
            "labels": ["stage:fix"],
            "metadata": {"wave": 2, "finding_ref": "missing"},
        }
    }
    with pytest.raises(ValueError, match="missing finding"):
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
        "own": item(["stage:fix"], "wave-a", finding_ref="f1"),
        "other": item(["stage:fix"], "wave-b", finding_ref="f2"),
        "f1": item([], reviewer="own-reviewer"),
        "f2": item([], reviewer="other-reviewer"),
    }
    assert filing_reviewers(beads, 2, lambda *_: {}, "qa") == ["own-reviewer"]
