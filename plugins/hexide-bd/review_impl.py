import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import NoReturn

from atm_bd_types import ErrorId, Refusal

if __package__:
    from .hexide_worktree import NoWorktree, worktree_for
else:
    from hexide_worktree import NoWorktree, worktree_for

ROOT = Path(__file__).resolve().parent / "assets"


class ReviewFailure(ValueError):
    def __init__(self, refusal):
        self.refusal = refusal
        super().__init__(refusal.message() if isinstance(refusal, Refusal) else refusal)


class RecordsMissing(ReviewFailure):
    code = "RECORDS.MISSING"


def refuse(cause: str = "", *, reason: str = "") -> NoReturn:
    code = ErrorId.ATM_UNAVAILABLE if reason else ErrorId.PHASE_CONFIG_INVALID
    raise ReviewFailure(
        Refusal(code, **({"reason": reason} if reason else {"cause": cause}))
    )


def launch(path, *, model="sonnet", runner=subprocess.run, lookup=worktree_for):
    task = ET.parse(path).getroot()
    inputs = json.loads(task.findtext("inputs") or "")
    launcher = task.find("launcher")
    if model != "sonnet" or launcher is None or launcher.get("model") != "sonnet":
        refuse("review requires model=sonnet; remove the override")
    aggressive = inputs["mode"] == "aggressive"
    keys = ["scope", "hexide_root", "branch", "revision"]
    keys += ["repository_name", "reduce"] if aggressive else []
    if missing := [key for key in keys if not inputs.get(key)]:
        refuse(f"review missing {', '.join(missing)}; supply review inputs")
    try:
        worktree = lookup(inputs["branch"])
    except NoWorktree as error:
        refuse(str(error))
    inputs["worktree_path"] = worktree  # the reviewer agent reads it
    scopes = inputs["scope"]
    scopes = scopes.get("modules", []) if isinstance(scopes, dict) else scopes
    if not scopes:
        refuse("review missing scope.modules; supply review inputs")
    if aggressive:
        reduce = inputs["reduce"]
        for item in [reduce] if isinstance(reduce, str) else reduce:
            crate = item.split(":", 1)[0].strip()
            crate = crate if "/" in crate else "crates/" + crate
            if crate not in scopes:
                scopes = [*scopes, crate]
    else:
        if not inputs.get("records_root"):
            raise RecordsMissing(
                "RECORDS.MISSING: supply records_root and retry the review."
            )
        if not isinstance(inputs["scope"], dict):
            inputs["scope"] = {"kind": "slice", "modules": scopes}
    output = task.findtext("output-path")
    suffix = "-aggressive" if aggressive else ""
    agent = ROOT / "agents" / f"hexide-bd-reviewer{suffix}.md"
    prompt = json.dumps({**inputs, "output_path": output})
    if aggressive:
        prompt = (ROOT / "references/hexide-review-run-prompt.txt").read_text()
        values = {
            "<agent-path>": str(agent),
            "<repository-root>": worktree,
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
        f"{json.dumps(prompt)} Save the returned review JSON to {output}; return completion status only."
    )
    command = (
        "claude --print --model sonnet --no-session-persistence --tools Agent,Read,Glob,Grep,Bash,Write "
        "--allowedTools Agent,Read,Glob,Grep,Bash,Write --permission-mode dontAsk --output-format stream-json --verbose"
    ).split()
    try:
        return runner(
            command + ["--agents", json.dumps({"hexide-review": reviewer}), request],
            cwd=worktree,
            capture_output=True,
            text=True,
            check=True,
            timeout=1800,
        ).stdout
    except subprocess.TimeoutExpired:
        refuse(reason="Claude review exceeded 1800s; check the reviewer and retry")


if __name__ == "__main__":
    try:
        sys.stdout.write(launch(sys.argv[1]))
    except (ReviewFailure, OSError, subprocess.SubprocessError) as error:
        sys.exit(str(error))
