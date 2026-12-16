import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from typing import NoReturn

import sc_compose
from atm_bd_types import ErrorId, Refusal

from .hexide_worktree import ROOT, NoWorktree, worktree_for

MODEL = "sonnet"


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
    except (ET.ParseError, json.JSONDecodeError) as error:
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
            if crate not in scopes:
                scopes = [*scopes, crate]
    else:
        if not inputs.get("records_root"):
            refuse(
                "review missing records_root; supply records_root and retry the review"
            )
        if not isinstance(inputs["scope"], dict):
            inputs["scope"] = {"kind": "slice", "modules": scopes}
    suffix = "-aggressive" if aggressive else ""
    agent = ROOT / "agents" / f"hexide-bd-reviewer{suffix}.md"
    if aggressive:
        template = (ROOT / "references/hexide-review-run-prompt.txt.j2").resolve()
        prompt = sc_compose.compose_file(
            sc_compose.ComposeRequest(
                str(template.parent),
                sc_compose.ComposeMode.file(str(template)),
                vars_input={
                    **inputs,
                    "agent_path": str(agent),
                    "scope": scopes,
                    "output_path": output,
                },
                policy=sc_compose.ComposePolicy(strict_undeclared_variables=True),
            )
        ).rendered_text
    else:
        prompt = json.dumps({**inputs, "output_path": output})
    reviewer = {
        "description": "Read-only pinned review",
        "prompt": agent.read_text(),
        "model": MODEL,
        "tools": ["Read", "Glob", "Grep", "Bash", "Write"],
    }
    request = f"{prompt}\nWrite the review JSON to {output}."
    command = (
        f"claude --print --model {MODEL} --no-session-persistence --tools Read,Glob,Grep,Bash,Write "
        "--allowedTools Read,Glob,Grep,Bash,Write --permission-mode dontAsk --output-format stream-json --verbose"
    ).split()
    try:
        return runner(
            command
            + [
                "--agents",
                json.dumps({"hexide-review": reviewer}),
                "--agent",
                "hexide-review",
                request,
            ],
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
    except (
        ReviewFailure,
        OSError,
        subprocess.SubprocessError,
        sc_compose.ScComposeError,
    ) as error:
        sys.exit(str(error))
