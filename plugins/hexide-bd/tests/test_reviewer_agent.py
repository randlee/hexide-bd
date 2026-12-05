"""Check the reviewer startup version stays in sync with its metadata."""

from pathlib import Path

import yaml


def test_startup_version_matches_frontmatter():
    agent = Path(__file__).parents[1] / "agents/hexide-bd-reviewer.md"
    _, frontmatter, body = agent.read_text().split("---", 2)
    version = yaml.safe_load(frontmatter)["version"]
    assert version == "0.3.0"
    assert (
        f"On start, print `hexide-bd-reviewer v{version}` as the first output line."
        in body.splitlines()
    )
