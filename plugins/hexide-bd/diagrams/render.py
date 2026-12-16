#!/usr/bin/env python3
"""Render YAML diagrams beside the code and under site/diagrams, then sync ADRs."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

import yaml


def main(argv: list[str] | None = None) -> int:
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    site = root / "site/diagrams"
    site.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        for source in sorted(here.glob("*.yaml")):
            data = yaml.safe_load(source.read_text())
            data["hook_file"] = source.name
            variables = Path(temporary) / f"{source.stem}.json"
            variables.write_text(json.dumps(data))
            for template, output in (
                ("flow.md.j2", here / f"{source.stem}.md"),
                ("flow.html.j2", site / f"hexide-bd-{source.stem}.html"),
            ):
                subprocess.run(
                    [
                        "sc-compose",
                        "render",
                        "--file",
                        template,
                        "--var-file",
                        str(variables),
                        "--output",
                        str(output),
                    ],
                    cwd=here,
                    check=True,
                    capture_output=True,
                )
            subprocess.run(
                [
                    sys.executable,
                    str(root / "scripts/sync-diagram-adrs.py"),
                    "--vars",
                    str(variables),
                    "--markdown",
                    str(here / f"{source.stem}.md"),
                    "--adr-root",
                    str(root / "docs/hexide-bd/adr"),
                ],
                cwd=here,
                check=True,
            )
    subprocess.run(
        [sys.executable, str(root / "scripts/sync-design-pages.py")],
        cwd=here,
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
