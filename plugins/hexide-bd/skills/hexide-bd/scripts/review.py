"""Run the selected review method as a fresh native Claude Agent on Sonnet."""

import json
import shlex
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from atm_bd_types import ErrorId, Refusal

ROOT = Path(__file__).resolve().parents[3]


class ReviewFailure(ValueError):
    def __init__(self, refusal):
        self.refusal = refusal
        super().__init__(refusal.message())


def invalid(reason):
    raise ReviewFailure(Refusal(ErrorId.PHASE_CONFIG_INVALID, cause=reason))


def launch(path, *, model="sonnet", runner=subprocess.run):
    task = ET.parse(path).getroot()
    inputs = json.loads(task.findtext("inputs"))
    if model != "sonnet" or task.find("launcher").get("model") != "sonnet":
        invalid("review requires model=sonnet; remove the override")
    aggressive = inputs["mode"] == "aggressive"
    keys = ["scope", "hexide_root", "consumers", "worktree_path", "revision"]
    if aggressive:
        keys += ["repository_name", "consumer_name"]
    missing = [key for key in keys if not inputs.get(key)]
    if missing:
        invalid(f"review missing {', '.join(missing)}; supply review inputs")
    output = task.findtext("output-path")
    agent = (
        ROOT
        / "agents"
        / (
            "hexide-bd-reviewer-aggressive.md"
            if aggressive
            else "hexide-bd-reviewer.md"
        )
    )
    prompt = json.dumps({**inputs, "output_path": output})
    if aggressive:
        prompt = (ROOT / "references/hexide-review-run-prompt.txt").read_text()
        values = {
            "<agent-path>": str(agent),
            "<repository-root>": inputs["worktree_path"],
            "<path to hexide checkout at db38b1c>": inputs["hexide_root"],
            "<wave-1 head sha>": inputs["revision"],
            "<scope>": ", ".join(inputs["scope"]),
            "<consumer-checkouts>": ", ".join(inputs["consumers"]),
            "<repository-name>": inputs["repository_name"],
            "<consumer-name>": inputs["consumer_name"],
            "<out-dir>/<scope-name>.json": output,
        }
        for key, value in values.items():
            prompt = prompt.replace(key, value)
    reviewer = {
        "description": "Read-only pinned review",
        "prompt": agent.read_text(),
        "model": "sonnet",
    }
    request = (
        "Use Agent once, subagent_type=hexide-review, model=sonnet; pass this JSON-decoded prompt verbatim: "
        + json.dumps(prompt)
    )
    command = shlex.split(
        "claude --print --model sonnet --no-session-persistence --tools Agent,Read,Glob,Grep,Bash,Write "
        "--allowedTools Agent,Read,Glob,Grep,Bash,Write --permission-mode dontAsk --output-format stream-json --verbose"
    )
    try:
        return runner(
            command + ["--agents", json.dumps({"hexide-review": reviewer}), request],
            cwd=inputs["worktree_path"],
            capture_output=True,
            text=True,
            check=True,
            timeout=1800,
        ).stdout
    except subprocess.TimeoutExpired as error:
        raise ReviewFailure(
            Refusal(
                ErrorId.ATM_UNAVAILABLE,
                reason="Claude review exceeded 1800s; check the reviewer and retry",
            )
        ) from error


if __name__ == "__main__":
    try:
        sys.stdout.write(launch(sys.argv[1]))
    except (ReviewFailure, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
