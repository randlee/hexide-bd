"""Run the selected review method as a fresh native Claude Agent on Sonnet."""

import json
import shlex
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from atm_bd_types import ErrorId, Refusal

ROOT = Path(__file__).resolve().parent


class ReviewFailure(ValueError):
    def __init__(self, refusal):
        self.refusal = refusal
        super().__init__(refusal.message())


class RecordsMissing(ReviewFailure):
    code = "RECORDS.MISSING"

    def __init__(self, fields):
        ValueError.__init__(
            self, f"{self.code}: supply {', '.join(fields)} and retry the review."
        )


def invalid(reason):
    raise ReviewFailure(Refusal(ErrorId.PHASE_CONFIG_INVALID, cause=reason))


def launch(path, *, model="sonnet", runner=subprocess.run):
    task = ET.parse(path).getroot()
    inputs = json.loads(task.findtext("inputs"))
    if model != "sonnet" or task.find("launcher").get("model") != "sonnet":
        invalid("review requires model=sonnet; remove the override")
    aggressive = inputs["mode"] == "aggressive"
    keys = ["scope", "hexide_root", "worktree_path", "revision"]
    if aggressive:
        keys += ["repository_name", "reduce"]
    missing = [key for key in keys if not inputs.get(key)]
    if missing:
        invalid(f"review missing {', '.join(missing)}; supply review inputs")
    scopes = inputs["scope"]
    if isinstance(scopes, dict):
        scopes = scopes.get("modules", [])
    if not scopes:
        invalid("review missing scope.modules; supply review inputs")
    if aggressive:
        reduce = inputs["reduce"]
        for item in [reduce] if isinstance(reduce, str) else reduce:
            crate = item.split(":", 1)[0].strip()
            target = crate if "/" in crate else "crates/" + crate
            if target not in scopes:
                scopes = [*scopes, target]
    else:
        missing_records = [
            key for key in ("layer_record", "records_root") if not inputs.get(key)
        ]
        if missing_records:
            raise RecordsMissing(missing_records)
        if not isinstance(inputs["scope"], dict):
            inputs["scope"] = {"kind": "slice", "modules": scopes}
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
            "<scope>": ", ".join(scopes),
            "<consumer-checkouts>": ", ".join(inputs.get("consumers") or []) or "none",
            "<repository-name>": inputs["repository_name"],
            "<consumer-name>": inputs.get("consumer_name") or "none",
            "<out-dir>/<scope-name>.json": output,
        }
        for key, value in values.items():
            prompt = prompt.replace(key, value)
    reviewer = {
        "description": "Read-only pinned review",
        "prompt": agent.read_text(),
        "model": "sonnet",
        "tools": ["Read", "Glob", "Grep", "Bash", "Write"],
    }
    request = (
        "Use Agent once, subagent_type=hexide-review, model=sonnet; pass this JSON-decoded prompt verbatim: "
        + json.dumps(prompt)
        + " Save the returned review JSON to "
        + str(output)
        + "; return completion status only."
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
