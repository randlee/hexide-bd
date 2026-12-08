"""Copy the full rendered flow Mermaid into its YAML-selected ADR's one Mermaid block."""

import argparse
import json
import re
from pathlib import Path


def sync(variables: Path, markdown: Path, adr_root: Path, check: bool = False) -> None:
    record_id = json.loads(variables.read_text()).get("adr")
    if not record_id:
        return
    target = adr_root / f"{record_id}.md"
    diagrams = re.findall(rb"```mermaid\n.*?\n```", markdown.read_bytes(), re.S)
    if len(diagrams) != 1:
        raise ValueError(f"{markdown}: expected one generated Mermaid block")
    original = target.read_bytes()
    found = re.findall(rb"```mermaid\n.*?\n```", original, re.S)
    if len(found) != 1:
        raise ValueError(f"{target}: expected one Mermaid block")
    prefix, _, suffix = original.partition(found[0])
    rendered = prefix + diagrams[0] + suffix
    if check and rendered != original:
        raise ValueError(
            f"{target}: Mermaid differs; run plugins/hexide-bd/diagrams/render.sh"
        )
    if not check and rendered != original:
        target.write_bytes(rendered)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vars", type=Path, required=True)
    parser.add_argument("--markdown", type=Path, required=True)
    parser.add_argument("--adr-root", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    sync(args.vars, args.markdown, args.adr_root, args.check)
