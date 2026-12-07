"""Exercise YAML-to-ADR regeneration and reject a stale embedded diagram."""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def sync_pages():
    path = ROOT / "scripts/sync-design-pages.py"
    spec = importlib.util.spec_from_file_location("sync_design_pages", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_render_regenerates_adr_mermaid_and_preserves_authored_sections(tmp_path):
    if not shutil.which("sc-compose"):
        pytest.skip("sc-compose is required for diagram generation")
    relative = Path("plugins/hexide-bd/diagrams")
    diagrams = tmp_path / relative
    shutil.copytree(
        ROOT / relative, diagrams, ignore=shutil.ignore_patterns(".sc-compose")
    )
    records = tmp_path / "docs/hexide-bd/adr"
    shutil.copytree(ROOT / "docs/hexide-bd/adr", records)
    (tmp_path / "scripts").mkdir()
    for script in ("sync-diagram-adrs.py", "sync-design-pages.py"):
        shutil.copy2(ROOT / "scripts" / script, tmp_path / "scripts")
    shutil.copytree(ROOT / "site/design", tmp_path / "site/design")
    target = records / "ADR-HXB-0003.md"
    original = target.read_bytes()
    assert b"flowchart TD" in original
    target.write_bytes(original.replace(b"flowchart TD", b"flowchart LR", 1))
    variables = tmp_path / "vars.json"
    variables.write_text(json.dumps({"adr": "ADR-HXB-0003"}))
    check = [
        sys.executable,
        str(tmp_path / "scripts/sync-diagram-adrs.py"),
        "--vars",
        str(variables),
        "--markdown",
        str(diagrams / "task-start.md"),
        "--adr-root",
        str(records),
        "--check",
    ]
    stale = subprocess.run(check, capture_output=True, text=True, timeout=1800)
    assert stale.returncode != 0 and "Mermaid differs" in stale.stderr
    subprocess.run(
        ["sh", str(diagrams / "render.sh")],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
        timeout=1800,
    )
    assert target.read_bytes() == original
    subprocess.run(check, capture_output=True, text=True, check=True, timeout=1800)
    pages = sync_pages()
    for name, rid in [
        ("task-start", "ADR-HXB-0003"),
        ("dev-fix-close", "ADR-HXB-0004"),
        ("cron", "ADR-HXB-0005"),
    ]:
        spec = yaml.safe_load((diagrams / f"{name}.yaml").read_text())
        source = (
            pages.mermaid(spec).encode()  # the ADR shows the page diagram
            if any("page" in d for d in spec["decisions"])
            else (diagrams / f"{name}.md").read_bytes()
        )
        rendered = source.split(b"```mermaid\n", 1)[1].split(b"\n```", 1)[0]
        embedded = (
            (records / f"{rid}.md")
            .read_bytes()
            .split(b"```mermaid\n", 1)[1]
            .split(b"\n```", 1)[0]
        )
        assert embedded == rendered
