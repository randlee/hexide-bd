import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from typing import NoReturn

from atm_bd_types import ErrorId, Refusal

from .hexide_worktree import ROOT, NoWorktree, worktree_for

MODEL = "sonnet"
TIMEOUT_S = 1800
TOOLS = ["Read", "Glob", "Grep", "Bash", "Write"]


class ReviewFailure(ValueError):
    def __init__(self, refusal):
        self.refusal = refusal
        super().__init__(refusal.message())


def refuse(cause: str = "", *, reason: str = "") -> NoReturn:
    code = ErrorId.ATM_UNAVAILABLE if reason else ErrorId.PHASE_CONFIG_INVALID
    raise ReviewFailure(
        Refusal(code, **({"reason": reason} if reason else {"cause": cause}))
    )


def launch(path, *, runner=subprocess.run, lookup=worktree_for):
    try:
        task = ET.parse(path).getroot()
        inputs = json.loads(task.findtext("inputs") or "")
    except (ET.ParseError, json.JSONDecodeError, OSError) as error:
        refuse(f"review input parse failed: {error}")
    if not isinstance(inputs, dict):
        refuse("review inputs must be an object")
    if inputs.get("mode") not in ("aggressive", "normal", "conservative"):
        refuse("review missing or invalid mode; use aggressive, normal or conservative")
    output = task.findtext("output-path")
    if not output or not output.strip():
        refuse("review missing output-path; supply a review output path")
    aggressive = inputs["mode"] == "aggressive"
    keys = ["scope", "hexide_root", "branch", "revision"]
    if missing := [key for key in keys if not inputs.get(key)]:
        refuse(f"review missing {', '.join(missing)}; supply review inputs")
    try:
        worktree = lookup(inputs["branch"])
    except NoWorktree as error:
        refuse(str(error))
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        refuse(reason=f"Git worktree lookup failed: {error}")
    inputs["worktree_path"] = inputs["repo_root"] = worktree
    scopes = inputs["scope"]
    scopes = scopes.get("modules", []) if isinstance(scopes, dict) else scopes
    if not scopes:
        refuse("review missing scope.modules; supply review inputs")
    if not aggressive:
        if not inputs.get("records_root"):
            refuse(
                "review missing records_root; supply records_root and retry the review"
            )
        if not isinstance(inputs["scope"], dict):
            inputs["scope"] = {"kind": "slice", "modules": scopes}
    suffix = "-aggressive" if aggressive else ""
    agent = ROOT / "agents" / f"hexide-bd-reviewer{suffix}.md"
    prompt = json.dumps({**inputs, "output_path": output})
    reviewer = {
        "description": "Read-only pinned review",
        "prompt": agent.read_text(),
        "model": MODEL,
        "tools": TOOLS,
    }
    tools = ",".join(TOOLS)
    command = (
        f"claude --print --model {MODEL} --no-session-persistence --tools {tools} "
        f"--allowedTools {tools} --permission-mode dontAsk --output-format stream-json --verbose"
    ).split()
    try:
        return runner(
            command
            + [
                "--agents",
                json.dumps({"hexide-review": reviewer}),
                "--agent",
                "hexide-review",
                prompt,
            ],
            cwd=worktree,
            capture_output=True,
            text=True,
            check=True,
            timeout=TIMEOUT_S,
        ).stdout
    except subprocess.TimeoutExpired:
        refuse(
            reason=f"Claude review exceeded {TIMEOUT_S}s; check the reviewer and retry"
        )
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or "")[-2000:]
        refuse(reason=f"Claude review exited {error.returncode}: {detail}")
    except OSError as error:
        refuse(reason=f"Could not launch Claude review: {error}")


if __name__ == "__main__":
    try:
        sys.stdout.write(launch(sys.argv[1]))
    except (ReviewFailure, OSError) as error:
        sys.exit(str(error))
