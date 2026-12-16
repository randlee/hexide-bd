"""Phase aggregation uses the same outcome decoding as wave rendering."""

import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
collector_fixture = runpy.run_path(
    str(ROOT / "plugins/hexide-bd/tests/test_phase_collect_scope.py")
)["collector_fixture"]


def test_collector_decodes_empty_null_whitespace_and_colons(tmp_path):
    _, env, command = collector_fixture(tmp_path)
    wave = tmp_path / "wave-1"
    wave.mkdir()
    findings = [
        {"id": f"finding-{number}", "outcome": value}
        for number, value in enumerate(("", None, "fixed::\tsha", " declined reason"))
    ]
    (wave / "quality_wave_review.json").write_text(json.dumps({"findings": findings}))
    subprocess.run(
        command,
        cwd=tmp_path,
        env=env,
        check=True,
        capture_output=True,
        text=True,
        timeout=1800,
    )
    report = json.loads((tmp_path / "phase.json").read_text())
    assert report["headline"]["findings"] == 4
    assert report["headline"]["fixed"] == 1
    assert sum(row["declined"] for row in report["reviewers"]) == 1
