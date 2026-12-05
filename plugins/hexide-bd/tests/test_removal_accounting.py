"""Accounting uses controlled phase-wide finding beads, never timing or estimates as landed evidence."""

import json
import subprocess
from pathlib import Path


REFERENCES = Path(__file__).parents[1] / "references"


def test_accounting_preserves_prior_waves_and_uses_measured_landed_lines(tmp_path):
    findings = []
    for number, (crate, wave, disposition, estimate, actual) in enumerate(
        [
            ("core", 1, "landed", 100, 60),
            ("core", 1, "kept", 20, 0),
            ("core", 2, "obsolete", 10, 0),
            ("core", 2, "pending", 30, 0),
            ("store", 1, "landed", 40, 32),
            ("store", 2, "pending", 5, 0),
        ]
    ):
        findings.append(
            {
                "id": f"finding-{number}",
                "status": "open" if disposition == "pending" else "closed",
                "metadata": {
                    "crate": crate,
                    "wave": wave,
                    "removal_status": disposition,
                    "lines_saved": estimate,
                    "lines_added_elsewhere": 0,
                    "landed_lines": actual,
                    "commit": "landed-sha" if actual else "",
                    "sc_lint_delta": "controlled-before-after" if actual else "",
                    "reason": "owner reason"
                    if disposition in ("kept", "obsolete")
                    else "",
                },
            }
        )
    source = json.dumps({"findings": findings})
    variables = tmp_path / "vars.json"
    variables.write_text(source)
    output = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(REFERENCES / "removal-accounting.md.j2"),
            "--var-file",
            str(variables),
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert "| core | 160 | 60 | 20 | 10 | 30 |" in output
    assert "| store | 45 | 32 | 0 | 0 | 5 |" in output
    assert variables.read_text() == source


def test_missing_disposition_is_pending_and_missing_crate_is_error(tmp_path):
    variables = tmp_path / "missing.json"
    variables.write_text(
        json.dumps(
            {
                "findings": [
                    {
                        "id": "unclassified",
                        "metadata": {"crate": "core", "lines_saved": 9},
                    },
                    {
                        "id": "no-crate",
                        "metadata": {"lines_saved": 7, "removal_status": "pending"},
                    },
                ]
            }
        )
    )
    result = subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--file",
            str(REFERENCES / "removal-accounting.md.j2"),
            "--var-file",
            str(variables),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "| core | 9 | 0 | 0 | 0 | 9 |" in result.stdout
    assert "| ERROR: no-crate missing crate |" in result.stdout
    assert "|  |" not in result.stdout
