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
# The aggressive reviewer is hexide's reviewer, renamed (test_reviewer_agent.py).
REVIEWER = "plugins/hexide/agents/hexide-reviewer.md"
AGGRESSIVE = ROOT.parents[1] / "agents/hexide-bd-reviewer-aggressive.md"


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
    hexide = urllib.request.urlopen(RAW + REVIEWER, timeout=30).read().decode()
    ours = AGGRESSIVE.read_text()
    ours = ours.replace("name: hexide-bd-reviewer\n", "name: hexide-reviewer\n", 1)
    ours = ours.replace("# hexide-review\n", "# hexide-reviewer\n", 1)
    ours = ours.replace(
        "restricting code growth: `.atm-bd/hexide-bd-lite/resources/hexide-sprint-plan-guidelines.md`",
        "[restricting code growth](../../../docs/guidelines/code-growth.md)",
        1,
    )
    hexide = "".join(
        l for l in hexide.splitlines(True) if not l.startswith("generated: ")
    )
    if ours != hexide:
        stale.append(
            f"{REVIEWER} (copy by hand into {AGGRESSIVE.name}; --update skips it)"
        )
    for path in stale:
        print(f"{'updated' if update else 'STALE'}: {path}")
    if update and any(REVIEWER in path for path in stale):
        return 1
    if stale and not update:
        print(
            "run: python3 .github/scripts/hexide_refs.py --update, then atm-bd install"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main("--update" in sys.argv[1:]))
