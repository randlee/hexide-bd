"""Every CODEOWNERS rule points to tracked files."""

from pathlib import Path
import subprocess


def test_codeowners_patterns_match_tracked_files():
    root = Path(__file__).resolve().parents[1]
    for line in (root / ".github/CODEOWNERS").read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        pattern, *owners = line.split()
        assert owners == ["@randlee"], line
        assert subprocess.check_output(
            ["git", "ls-files", "--", pattern.removeprefix("/")], cwd=root, text=True
        ).strip(), pattern


def test_hook_specs_implementations_and_tests_are_owned():
    root = Path(__file__).resolve().parents[1]
    rules = {
        line.split()[0]
        for line in (root / ".github/CODEOWNERS").read_text().splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    required = [
        *root.glob("plugins/hexide-bd/diagrams/*.yaml"),
        *root.glob("plugins/hexide-bd/skills/hexide-bd-lite/scripts/*.py"),
        *(
            root / "plugins/hexide-bd" / name
            for name in (
                "hexide_checks.py",
                "simple_cron.py",
            )
        ),
        *(
            root / "plugins/hexide-bd/tests" / name
            for name in (
                "test_simple_cron_diagram.py",
                "test_hexide_checks.py",
            )
        ),
    ]
    assert {"/" + path.relative_to(root).as_posix() for path in required} <= rules
