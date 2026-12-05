"""hexide-lite ATM task.close hook. Register: atm hook register --module <this> --phase <x> --cwd <repo> task.close
Settings: .atm-bd/phase-<x>.toml (profile = "hexide-lite", profile_path, lead, root) and the profile.toml it names.
Applies only when the phase runs hexide-lite and the bead's parent chain reaches the phase root; else not-applicable.

A dev closes with `atm task close <bead> completed ...`; this decides. In order:
  1. the bead is the caller's and is closed ("fixed at <sha>" / "not_reproducible: <evidence>"), or blocked with
     "## Not done" in its notes (partial); for a sha: pushed, subject "<bead>: ", trailer "Bead: <bead>", paths inside
     the crate feature's metadata.paths;
  2. the caller has no unread messages and no pending acks;
  3. close the original task and trigger this phase cron to select subsequent work.
"""

TIMEOUT_MS = 2500

import json, re, subprocess, sys, tomllib
from pathlib import Path


class Refuse(Exception):
    pass


def run(*cmd, cwd=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=2)
    if p.returncode:
        raise Refuse(
            f"COMMAND.FAILED: {' '.join(cmd)}: {(p.stderr or p.stdout).strip()}"
        )
    return p.stdout.strip()


def show(bead):
    return json.loads(run("bd", "show", bead, "--json"))[0]


def meta_of(bead):
    feature = show(bead["parent"]) if bead.get("parent") else {}
    return {**(feature.get("metadata") or {}), **(bead.get("metadata") or {})}


def check_commit(bead_id, sha, meta):
    wt, paths = meta.get("worktree"), meta.get("paths") or []
    if not wt or not paths:
        raise Refuse(
            "BEAD.BRIEF: no worktree (wave bead) or paths (crate feature); ask the lead"
        )
    if subprocess.run(
        ["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=wt, capture_output=True
    ).returncode:
        raise Refuse(
            f"COMMIT.UNKNOWN: {sha} is not a commit in {wt}; put the full sha of your pushed commit in the close reason"
        )
    branch = run("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=wt)
    if subprocess.run(
        ["git", "merge-base", "--is-ancestor", sha, f"origin/{branch}"], cwd=wt
    ).returncode:
        raise Refuse(
            f"COMMIT.NOT_PUSHED: push {sha[:8]} to origin/{branch}, then close again"
        )
    msg = run("git", "log", "-1", "--format=%B", sha, cwd=wt)
    if not msg.startswith(f"{bead_id}: ") or f"Bead: {bead_id}" not in msg:
        raise Refuse(
            f"COMMIT.MESSAGE: first line '{bead_id}: <title>' and trailer 'Bead: {bead_id}' are required"
        )
    outside = [
        f
        for f in run(
            "git", "show", "--format=", "--name-only", sha, cwd=wt
        ).splitlines()
        if f
        and not any(
            f == p.rstrip("/") or f.startswith(p.rstrip("/") + "/") for p in paths
        )
    ]
    if outside:
        raise Refuse(f"COMMIT.OUTSIDE_MODULE: {outside}; commit only {paths}")


def check_bead(bead, caller):
    if bead.get("assignee") != caller:
        raise Refuse(f"BEAD.NOT_YOURS: assignee is {bead.get('assignee')}")
    reason, meta = bead.get("close_reason") or "", meta_of(bead)
    if bead.get("status") == "blocked" and "## Not done" in (bead.get("notes") or ""):
        return  # partial: the lead takes it from here
    if bead.get("status") != "closed":
        raise Refuse(
            "BEAD.OPEN: bd close <bead> --reason 'fixed at <sha>' (or 'not_reproducible: <test>'), "
            "or for partial: bd update <bead> --status blocked --append-notes '## Not done ...'; then close again"
        )
    if reason.startswith("not_reproducible:"):
        return
    m = re.fullmatch(r"fixed at ([0-9a-f]{7,40})", reason.strip())
    if not m:
        raise Refuse(
            "BEAD.REASON: close reason must be 'fixed at <sha>' or 'not_reproducible: <evidence>'"
        )
    check_commit(bead["id"], m.group(1), meta)


def check_inbox(caller):
    counts = json.loads(run("atm", "list", "--pending-ack", "--as", caller, "--json"))[
        "bucket_counts"
    ]
    if counts.get("unread") or counts.get("pending_ack"):
        raise Refuse(
            f"INBOX.NOT_CLEAR: {counts.get('unread')} unread, {counts.get('pending_ack')} pending ack; "
            "read and ack them, then close again"
        )


def phase_file(phase):
    """The phase's settings from its phase file and the profile.toml it names; None unless it runs hexide-lite."""
    try:
        data = tomllib.loads(
            (Path.cwd() / ".atm-bd" / f"phase-{phase}.toml").read_text()
        )
        if data.get("profile") != "hexide-lite":
            return None
        profile_path = Path.cwd() / data["profile_path"]
        profile = tomllib.loads(profile_path.read_text())
    except (OSError, KeyError, tomllib.TOMLDecodeError):
        return None
    if profile.get("name") != "hexide-lite":
        return None
    return {
        "root": data["root"],
        "lead": data["lead"],
        "assignment": (
            profile_path.parent / profile["templates"]["assignment"]
        ).resolve(),
        "retry_limit": profile.get("params", {}).get(
            "retry_limit", "10 tries, 1 minute apart"
        ),
    }


def under_root(bead, root):
    """The bead belongs to the phase when its parent chain reaches the phase root."""
    for _ in range(6):
        parent = bead.get("parent")
        if not parent:
            return False
        if parent == root:
            return True
        bead = show(parent)
    return False


def hook(envelope):
    req, custom = envelope.get("request", {}), phase_file(envelope.get("phase"))
    task = req.get("task_id") or req.get("task_complete")
    if envelope.get("hook") != "task.close" or not custom or not isinstance(task, str):
        return {"result": "not-applicable"}
    caller = envelope["caller"]["identity"]
    try:
        bead = show(task)
    except Refuse:
        return {
            "result": "not-applicable"
        }  # no bead (e.g. an escalation task): not this hook's close
    try:
        mine = (
            bead.get("issue_type") == "task"
            and "hexide-lite" in (bead.get("labels") or [])
            and under_root(bead, custom["root"])
        )
    except Refuse:
        mine = False
    if not mine:
        return {
            "result": "not-applicable"
        }  # never pass-through: that ends the chain for other phases' hooks
    try:
        check_bead(bead, caller)
        check_inbox(caller)
    except (Refuse, subprocess.TimeoutExpired, ValueError, KeyError) as e:
        return {"result": "refused", "message": str(e)}
    return {
        "result": "handled",
        "atm-action": [
            {"command": "task.close", "request": req},
            {
                "command": "cron.trigger",
                "request": {"phase": envelope["phase"], "delay_secs": 0},
            },
        ],
    }


if __name__ == "__main__":
    print(json.dumps(hook(json.load(sys.stdin))))
