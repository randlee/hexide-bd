"""The site index uses the shared phase report cards."""

import json
from importlib.metadata import version
from pathlib import Path
import shutil
import subprocess
import sys

from packaging.version import Version

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/build-site.py"


def test_site_build_lists_each_phase_once_and_links_its_report(tmp_path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    builder = scripts / "build-site.py"
    shutil.copy2(SCRIPT, builder)
    reports = tmp_path / "site/reports"
    for phase in ("rpt", "b"):
        folder = reports / "v0.1.17" / "hexide-bd-lite" / f"phase-{phase}"
        folder.mkdir(parents=True)
        (folder / "phase.json").write_text(
            json.dumps({"sprints": [], "generated_at": "2026-12-15"})
        )
        (folder / "index.html").write_text(
            '<title>Phase</title><a href="hexide-wave-1-report.html">Wave 1</a>'
        )
        (folder / "hexide-wave-1-report.html").write_text("<title>Wave 1</title>")
    diagram = tmp_path / "site/diagrams/flow.html"
    diagram.parent.mkdir(parents=True)
    diagram.write_text("<title>Flow</title>")
    subprocess.run(
        [sys.executable, str(builder)],
        cwd=tmp_path.parent,
        check=True,
        capture_output=True,
        text=True,
    )
    index = (reports / "index.html").read_text()
    if Version(version("atm-bd")) >= Version("0.25.37"):
        version_card = index.split('<section class="card">', 1)[1].split(
            "</section>", 1
        )[0]
        assert '<h2><a href="v0.1.17/index.html">v0.1.17</a></h2>' in version_card
    for phase in ("rpt", "b"):
        link = f'href="v0.1.17/hexide-bd-lite/phase-{phase}/index.html"'
        assert index.count(link) == 1
        if Version(version("atm-bd")) >= Version("0.25.37"):
            assert f"<a {link}>phase-{phase}</a>" in version_card
        else:
            assert f"<h2>phase-{phase}</h2>" in index
    assert "hexide-wave-1-report.html" not in index
    assert (
        "hexide-wave-1-report.html"
        in (reports / "v0.1.17/hexide-bd-lite/phase-b/index.html").read_text()
    )
    assert "flow.html" in (tmp_path / "site/diagrams/index.html").read_text()
