"""Check, or with --update refresh, plugins/hexide-bd/resources/hexide/ against hexide develop."""

import sys
import urllib.request
from pathlib import Path

RAW = "https://raw.githubusercontent.com/randlee/hexide/develop/"
ROOT = Path(__file__).resolve().parents[2] / "plugins/hexide-bd/resources/hexide"
PATHS = (
    "plugins/hexide/fragments/review-rules.md",
    "plugins/hexide/fragments/repo-context.md",
    "docs/guidelines/code-growth.md",
    "docs/guidelines/cross-repo.md",
    "docs/guidelines/deterministic-tests.md",
)


def main(update: bool) -> int:
    stale = []
    for path in PATHS:
        upstream = urllib.request.urlopen(RAW + path, timeout=30).read()
        local = ROOT / path
        if not local.exists() or local.read_bytes() != upstream:
            stale.append(path)
            if update:
                local.parent.mkdir(parents=True, exist_ok=True)
                local.write_bytes(upstream)
    for path in stale:
        print(f"{'updated' if update else 'STALE'}: {path}")
    if stale and not update:
        print("run: python3 .github/scripts/hexide_refs.py --update, then atm-bd install")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main("--update" in sys.argv[1:]))
