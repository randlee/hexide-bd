"""Release reports must be present and clean for each required profile and phase."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / ".github/scripts/check_release_reports.py"
)
spec = importlib.util.spec_from_file_location("check_release_reports", SCRIPT)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
PROFILES = ["hexide-bd-lite", "hexide-bd-swarm"]


def clean_reports(root):
    reports = root / "site/reports/v1.2.3"
    for profile in PROFILES:
        directory = reports / profile
        directory.mkdir(parents=True)
        (directory / "compiler.json").write_text(json.dumps({"issues": []}))
        (directory / "lint.txt").write_text("")
    phase = reports / "hexide-bd-lite/phase-b"
    phase.mkdir()
    (phase / "index.html").write_text("<title>Phase b</title>")
    return reports


def test_all_required_reports_pass(tmp_path):
    clean_reports(tmp_path)
    assert check.missing_reports("v1.2.3", PROFILES, tmp_path, ["b"]) == []


def test_phase_original_render_passes_for_new_release(tmp_path):
    reports = clean_reports(tmp_path)
    original = tmp_path / "site/reports/v0.1.21/hexide-bd-lite/phase-b"
    original.parent.mkdir(parents=True)
    (reports / "hexide-bd-lite/phase-b").rename(original)
    assert check.missing_reports("1.2.3", PROFILES, tmp_path, ["b"]) == []
    (reports / "hexide-bd-lite/compiler.json").unlink()
    errors = check.missing_reports("1.2.3", PROFILES, tmp_path, ["b"])
    assert len(errors) == 1 and "compile report missing" in errors[0]


def test_missing_original_report_names_the_phase(tmp_path):
    clean_reports(tmp_path)
    errors = check.missing_reports("1.2.3", PROFILES, tmp_path, ["b", "c"])
    assert len(errors) == 1
    assert "phase-c/index.html: phase report missing" in errors[0]


def test_phase_report_directory_is_not_a_render(tmp_path):
    reports = clean_reports(tmp_path)
    report = reports / "hexide-bd-lite/phase-b/index.html"
    report.unlink()
    report.mkdir()
    errors = check.missing_reports("1.2.3", PROFILES, tmp_path, ["b"])
    assert len(errors) == 1 and "phase-b/index.html" in errors[0]


@pytest.mark.parametrize(
    "relative, content, expected",
    [
        ("hexide-bd-lite/compiler.json", None, "compile report missing"),
        ("hexide-bd-lite/compiler.json", "{", "invalid compile report"),
        (
            "hexide-bd-lite/compiler.json",
            "{}",
            "compile issues array missing or invalid",
        ),
        ("hexide-bd-lite/compiler.json", '{"issues":[{}]}', "1 compile issue(s)"),
        ("hexide-bd-swarm/lint.txt", None, "lint report missing"),
        ("hexide-bd-swarm/lint.txt", "REFERENCE_NOT_FOUND", "lint findings present"),
        ("hexide-bd-lite/phase-b/index.html", None, "phase report missing"),
    ],
)
def test_missing_invalid_or_nonzero_reports_fail(tmp_path, relative, content, expected):
    reports = clean_reports(tmp_path)
    target = reports / relative
    if content is None:
        target.unlink()
    else:
        target.write_text(content)
    errors = check.missing_reports("1.2.3", PROFILES, tmp_path, ["b"])
    assert len(errors) == 1
    assert str(target) in errors[0] and expected in errors[0]


def test_prior_lettered_phases_use_configured_current_phase(tmp_path):
    settings = tmp_path / ".sc/plan-anchor/settings.yaml"
    settings.parent.mkdir(parents=True)
    settings.write_text('plan_dir: "docs/plans/phase-c"\n')
    for phase in ("a", "b", "c", "d", "rpt", "h1pre"):
        (tmp_path / "docs/plans" / f"phase-{phase}").mkdir(parents=True)
    assert check.required_phases(tmp_path) == ["b"]


def test_invalid_current_phase_is_not_silently_ignored(tmp_path):
    settings = tmp_path / ".sc/plan-anchor/settings.yaml"
    settings.parent.mkdir(parents=True)
    settings.write_text('plan_dir: "docs/plans/phase-rpt"\n')
    with pytest.raises(ValueError, match="plan_dir"):
        check.required_phases(tmp_path)


def test_cli_exits_nonzero_for_missing_report(tmp_path):
    reports = clean_reports(tmp_path)
    (reports / "hexide-bd-lite/phase-b/index.html").unlink()
    settings = tmp_path / ".sc/plan-anchor/settings.yaml"
    settings.parent.mkdir(parents=True)
    settings.write_text('plan_dir: "docs/plans/phase-c"\n')
    for phase in ("b", "c"):
        (tmp_path / "docs/plans" / f"phase-{phase}").mkdir(parents=True)
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--version", "1.2.3", "--root", str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "phase-b/index.html: phase report missing" in result.stdout
