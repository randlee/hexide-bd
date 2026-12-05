"""Launch the verbatim RUN reviewer on Claude Sonnet from a rendered assignment."""

import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def assignment(path):
    task = ET.parse(path).getroot()
    inputs = json.loads(task.findtext("inputs"))
    if task.find("launcher").get("model") != "sonnet":
        raise ValueError(
            "Review requires model=sonnet; render the shipped review assignment and retry."
        )
    return inputs, Path(task.findtext("output-path"))


def prompt(inputs, output):
    text = (ROOT / "references/hexide-review-run-prompt.txt").read_text()
    replacements = {
        "<path>/hexide-review-agent-0.2.0.md": str(
            ROOT / "agents/hexide-bd-reviewer.md"
        ),
        "<path to hexide checkout at db38b1c>": inputs["hexide_root"],
        "<sc-runtime worktree>": inputs["worktree_path"],
        "<wave-1 head sha>": inputs["revision"],
        "<scope>": ", ".join(inputs["scope"]),
        "<sc-agent checkout>, <atm-core checkout if present>": ", ".join(
            inputs["consumers"]
        ),
        "<out-dir>/<scope-name>.json": str(output),
    }
    for key, value in replacements.items():
        text = text.replace(key, value)
    return text


def launch(path, *, model="sonnet", runner=subprocess.run):
    if model != "sonnet":
        raise ValueError(
            "Review requires model=sonnet; remove the model override and retry."
        )
    inputs, output = assignment(path)
    reviewer = {
        "description": "Read-only Hexide review of one pinned scope",
        "prompt": (ROOT / "agents/hexide-bd-reviewer.md").read_text(),
        "model": "sonnet",
        "tools": ["Read", "Glob", "Grep", "Bash", "Write"],
    }
    request = (
        "Use the native Agent tool exactly once with subagent_type=hexide-review and model=sonnet. "
        "Pass this user prompt verbatim (decoded JSON string): "
        + json.dumps(prompt(inputs, output))
        + " Do not review yourself or add instructions. Wait for the reviewer; return completion status only."
    )
    result = runner(
        [
            "claude",
            "--print",
            "--model",
            "sonnet",
            "--no-session-persistence",
            "--agents",
            json.dumps({"hexide-review": reviewer}),
            "--tools",
            "Agent,Read,Glob,Grep,Bash,Write",
            "--allowedTools",
            "Agent,Read,Glob,Grep,Bash,Write",
            "--permission-mode",
            "dontAsk",
            "--output-format",
            "stream-json",
            "--verbose",
            request,
        ],
        cwd=inputs["worktree_path"],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assignment", type=Path)
    parser.add_argument("--model", choices=["sonnet"], default="sonnet")
    args = parser.parse_args()
    try:
        sys.stdout.write(launch(args.assignment, model=args.model))
    except (
        ValueError,
        KeyError,
        OSError,
        ET.ParseError,
        subprocess.SubprocessError,
    ) as error:
        parser.exit(1, f"Review failed: {error}\n")


if __name__ == "__main__":
    main()
