"""Check the reviewer startup version stays in sync with its metadata."""

from pathlib import Path

import yaml


def test_startup_version_matches_frontmatter():
    agent = Path(__file__).parents[1] / "agents/hexide-bd-reviewer.md"
    _, frontmatter, body = agent.read_text().split("---", 2)
    version = yaml.safe_load(frontmatter)["version"]
    assert version == "0.4.0"
    assert (
        f"On start, print `hexide-bd-reviewer v{version}` as the first output line."
        in body.splitlines()
    )


def test_findings_name_reviewer_and_reference():
    agent = Path(__file__).parents[1] / "agents/hexide-bd-reviewer.md"
    step = next(
        line for line in agent.read_text().splitlines() if line.startswith("7. ")
    )
    assert all(
        field in step
        for field in (
            "stage:finding",
            "metadata.reviewer=hexide-bd-reviewer",
            "metadata.finding_ref=[A|B|C]-<n>",
        )
    )
