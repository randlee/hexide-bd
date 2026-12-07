"""The phase landing prompts render with the required owner and evidence."""

import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]


@pytest.mark.parametrize(
    "name",
    [
        "land-assignment",
        "post-mortem-assignment",
        "architect-final-review-assignment",
        "architect-post-mortem-assignment",
    ],
)
def test_phase_landing_prompts_render(name, tmp_path):
    if not shutil.which("sc-compose"):
        pytest.skip("sc-compose is required")
    values = {
        "task_id": "phase-1",
        "phase": "p",
        "phase_lead": "lead",
        "integration_branch": "integrate/p",
        "worktree_path": "/work",
        "base_commit": "base",
        "frozen_commit": "frozen",
        "branch": "wave/1",
        "report_bead": "qa-1",
        "hexide_bd_repo": "/src/hexide-bd",
    }
    varfile = tmp_path / "vars.json"
    varfile.write_text(json.dumps(values))
    result = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(ROOT / "references" / f"{name}.xml.j2"),
            "--var-file",
            str(varfile),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    task = ET.fromstring(result.stdout)
    assert task.get("id") == "phase-1"
    steps = " ".join(step.text or "" for step in task.findall("steps/step"))
    if name == "land-assignment":
        assert "gh stack merge" in steps and "gh pr create --base" in steps
        assert "gh pr merge" in steps and "--match-head-commit" in steps
        assert "atm-bd stop --phase" in steps
        assert "hexide-report-render.sh hexide-wave-<n>-report.html" in steps
        assert "gh pr create --base develop" in steps and "pr_url=" in steps
    elif name == "post-mortem-assignment":
        assert "quality-mgr" in steps and "fast agents" in steps
        assert "every phase finding" in steps and "fix SHA" in steps
        assert "rejection reason" in steps and "unresolved" in steps
    elif name == "architect-post-mortem-assignment":
        for section in ("went_sideways", "helped", "real_issues", "recommendations"):
            assert f"`{section}`" in steps
        assert "/src/hexide-bd" in steps and "background explore agents" in steps
        assert "index.html" in steps and "gh pr create --base develop" in steps
        assert steps.index("atm task close") < steps.index("bd close")
    else:
        assert (
            "architect final review" in steps
            and "agents/hexide-bd-architect.md" in steps
        )


def test_post_mortem_reference_requires_complete_landed_or_rejected_inventory():
    reference = (ROOT / "references/post-mortem.md").read_text()
    assert "bd list --all" in reference and "-n 0" in reference
    assert "git merge-base --is-ancestor" in reference
    assert "finding id | fix SHA | landed yes/no" in reference
    assert "finding id | rejected | reason" in reference
    assert "unresolved" in reference
