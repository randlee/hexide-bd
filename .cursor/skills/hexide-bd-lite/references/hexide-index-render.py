"""Render <site>/hexide/index.html: one card per phase report, most recent first.

Usage: python3 hexide-index-render.py <site>
A phase report is any folder named phase-<x> under <site> holding phase.json or
hexide-wave-<n>-report.html. Phases with phase.json sort by start, newest first;
phases still in progress (no phase.json) come first, by phase letter descending.
"""

import argparse
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

WAVE = re.compile(r"hexide-wave-(\d+)-report\.html")


def collect(site: Path, index_dir: Path) -> list[dict]:
    found: dict[str, dict] = {}
    for folder in sorted(site.rglob("phase-*")):
        if not folder.is_dir():
            continue
        waves = sorted(
            int(m.group(1)) for f in folder.iterdir() if (m := WAVE.fullmatch(f.name))
        )
        summary = folder / "phase.json"
        if not waves and not summary.is_file():
            continue
        data = json.loads(summary.read_text()) if summary.is_file() else {}
        page = (
            "index.html"
            if (folder / "index.html").is_file()
            else f"hexide-wave-{waves[-1]}-report.html"
        )
        start, end = data.get("start", "")[:10], data.get("end", "")[:10]
        pr = data.get("pr") or {}
        entry = {
            "phase": folder.name.removeprefix("phase-"),
            "href": os.path.relpath(folder / page, index_dir),
            "dates": start if start == end else f"{start} → {end}" if start else "",
            "wall_h": data.get("wall_h"),
            "waves": len(waves)
            or len({p.name for p in folder.glob("wave-*") if p.is_dir()}),
            "pr_number": str(pr.get("number", "")),
            "complete": summary.is_file(),
            "start": data.get("start", ""),
        }
        prior = found.get(entry["phase"])
        if prior is None or (entry["complete"], entry["waves"]) > (
            prior["complete"],
            prior["waves"],
        ):
            found[entry["phase"]] = entry
    return sorted(
        found.values(),
        key=lambda e: (not e["complete"], e["start"], e["phase"]),
        reverse=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site")
    args = parser.parse_args(argv)
    here = Path(__file__).resolve().parent
    site = Path(args.site).resolve()
    output = site / "hexide" / "index.html"
    output.parent.mkdir(parents=True, exist_ok=True)
    phases = collect(site, output.parent)
    with tempfile.TemporaryDirectory() as temporary:
        variables = Path(temporary) / "index.json"
        variables.write_text(json.dumps({"phases": phases}))
        subprocess.run(
            [
                "sc-compose",
                "render",
                "--root",
                str(here),
                "--strict",
                "--check-render",
                "--file",
                str(here / "hexide-index.html.j2"),
                "--var-file",
                str(variables),
                "--output",
                str(output),
            ],
            cwd=temporary,
            check=True,
            timeout=1800,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
