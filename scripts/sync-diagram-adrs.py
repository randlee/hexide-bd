"""Copy one rendered Mermaid block into its YAML-selected ADR's generated region."""

import argparse
import importlib.util
import json
import re
from pathlib import Path


def pages():
    path = Path(__file__).with_name("sync-design-pages.py")
    spec = importlib.util.spec_from_file_location("sync_design_pages", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BEGIN = b"<!-- BEGIN GENERATED MERMAID -->\n"
END = b"\n<!-- END GENERATED MERMAID -->"


def sync(variables: Path, markdown: Path, adr_root: Path, check: bool = False) -> None:
    record_id = json.loads(variables.read_text()).get("adr")
    if not record_id:
        return
    target = adr_root / f"{record_id}.md"
    spec = json.loads(variables.read_text())
    if any(
        "page" in d for d in spec.get("decisions", [])
    ):  # the ADR shows the page diagram
        diagrams = [pages().mermaid(spec).encode()]
    else:
        diagrams = re.findall(rb"```mermaid\n.*?\n```", markdown.read_bytes(), re.S)
    if len(diagrams) != 1:
        raise ValueError(f"{markdown}: expected one generated Mermaid block")
    original = target.read_bytes()
    prefix, begin, rest = original.partition(BEGIN)
    _, end, suffix = rest.partition(END)
    if not begin or not end:
        raise ValueError(f"{target}: missing generated Mermaid markers")
    rendered = prefix + begin + diagrams[0] + end + suffix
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
