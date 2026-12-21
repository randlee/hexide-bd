import importlib.util
import json
import shutil
from pathlib import Path

import pytest

REFERENCES = Path(__file__).resolve().parents[1] / "plugins/hexide-bd/references"


def load():
    spec = importlib.util.spec_from_file_location(
        "index", REFERENCES / "hexide-index-render.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def phase(folder: Path, start=None, waves=1, index=True):
    folder.mkdir(parents=True)
    for n in range(1, waves + 1):
        (folder / f"hexide-wave-{n}-report.html").write_text("w")
    if start:
        (folder / "phase.json").write_text(
            json.dumps(
                {
                    "start": f"{start} 01:00 UTC",
                    "end": f"{start} 09:00 UTC",
                    "wall_h": 8.0,
                    "pr": {"number": "7"},
                }
            )
        )
    if index:
        (folder / "index.html").write_text("i")


def test_cards_newest_first_and_in_progress_on_top(tmp_path):
    site = tmp_path / "site"
    phase(site / "hexide/phase-a", "2026-01-01")
    phase(site / "reports/v1/lite/phase-b", "2026-02-01", waves=3)
    phase(site / "hexide/phase-c", waves=2, index=False)
    (site / "hexide/phase-z-empty").mkdir()
    cards = load().collect(site, site / "hexide")
    assert [c["phase"] for c in cards] == ["c", "b", "a"]
    assert (
        cards[0]["href"] == "phase-c/hexide-wave-2-report.html"
        and not cards[0]["complete"]
    )
    assert cards[1]["href"] == "../reports/v1/lite/phase-b/index.html"
    assert cards[1]["waves"] == 3 and cards[1]["pr_number"] == "7"


def test_duplicate_phase_prefers_completed_report(tmp_path):
    site = tmp_path / "site"
    phase(site / "hexide/phase-j", waves=1, index=False)
    phase(site / "reports/v1/lite/phase-j", "2026-03-01", waves=11)
    (cards,) = [load().collect(site, site / "hexide")]
    assert len(cards) == 1 and cards[0]["href"].startswith("../reports/")


@pytest.mark.skipif(
    shutil.which("sc-compose") is None, reason="sc-compose not installed"
)
def test_renders_index_with_sc_compose(tmp_path):
    site = tmp_path / "site"
    phase(site / "hexide/phase-a", "2026-01-01")
    phase(site / "hexide/phase-b", "2026-02-01")
    assert load().main([str(site)]) == 0
    html = (site / "hexide/index.html").read_text()
    assert html.index("Phase b") < html.index("Phase a")
    assert 'href="phase-b/index.html"' in html
