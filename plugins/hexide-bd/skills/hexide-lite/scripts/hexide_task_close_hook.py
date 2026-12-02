"""hexide-lite ATM task.close hook. Register: atm hook register --module <this> --phase <x> --cwd <repo> task.close
Settings: .atm-bd/phase-<x>.toml (profile = "hexide-lite", profile_path, lead, root) and the profile.toml it names.
Applies only when the phase runs hexide-lite and the bead's parent chain reaches the phase root; else not-applicable.

`atm task close <bead> completed ...` is decided in order: 1. the bead is the caller's and closed ("fixed at <sha>":
pushed, subject "<bead>: ", trailer "Bead: <bead>", paths inside the feature's metadata.paths; "not_reproducible: ..."),
or blocked with "## Not done" (partial); a qa-check bead closes "verified at <sha>" or "failed: <bead>", no commit.
2. the caller has no unread messages or pending acks. 3. the reply assigns the caller's next ready hexide-lite bead and
each qa-check this close unblocked (metadata.checks), at the worktree's pushed head now, never the fix commit.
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
    if "qa-check" in (bead.get("labels") or []):
        if not re.fullmatch(r"verified at [0-9a-f]{7,40}|failed: \S.*", reason.strip()):
            raise Refuse(
                "BEAD.REASON: a QA check closes 'verified at <head sha>' or 'failed: <new finding bead>'"
            )
        return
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
        "assignment": profile_path.parent / profile["templates"]["assignment"],
        "retry_limit": profile.get("params", {}).get(
            "retry_limit", "10 tries, 1 minute apart"
        ),
    }


def under_root(bead, root):
    """The bead belongs to the phase when its parent chain reaches the phase root."""
    for _ in range(6):
        if not bead.get("parent") or bead["parent"] == root:
            return bead.get("parent") == root
        bead = show(bead["parent"])
    return False


def assign_action(envelope, bead, custom):
    meta, req = meta_of(bead), dict(envelope["request"])
    values = {
        "task_id": bead["id"],
        "worktree_path": meta.get("worktree"),
        "base_commit": meta.get("base_commit"),
        "module": meta.get("module"),
        "paths": ", ".join(meta.get("paths") or []),
        "commands": meta.get("commands"),
        "lead": custom["lead"],
        "retry_limit": custom["retry_limit"],
    }
    template = custom["assignment"]
    # Review the pushed head at dispatch, which contains the fix.
    if "qa-check" in (bead.get("labels") or []):
        wt = meta.get("worktree")
        branch = run("git", "rev-parse", "--abbrev-ref", "HEAD", cwd=wt)
        head = run("git", "rev-parse", f"origin/{branch}", cwd=wt)
        values.update(
            checks=meta.get("checks"),
            reviewer=meta.get("reviewer") or "req-qa",
            file=meta.get("file") or "",
            head=head,
        )
        template = template.parent / "qa-check.xml.j2"
    for f in (
        "task_complete",
        "task_op",
        "parent_message_id",
        "thread_mode",
        "placement",
        "origin_message_id",
        "origin_timestamp",
        "acknowledges_message_id",
        "activity_observation",
        "caller_chat_id",
    ):
        req.pop(f, None)
    req.update(
        caller_identity=custom["lead"],
        caller_team=envelope["team"],
        task_id=bead["id"],
        to={"agent": bead["assignee"], "team": envelope["team"]},
        requires_ack=False,
        summary_override=None,
        classification={"category": None, "tags": [], "content_format": None},
        message_source={
            "Template": {
                "canonical_template_path": str(template),
                "canonical_template_root": str(template.parent),
                "raw_file_bytes": list(template.read_bytes()),
                "input_defaults": {},
                "var_file_values": values,
                "explicit_values": {},
                "environment_values": {},
            }
        },
    )
    return {"command": "task.assign", "as": custom["lead"], "request": req}


def ready_beads(label, *filters):
    return json.loads(
        run("bd", "ready", "-l", label, *filters, "-n", "0", "--json") or "[]"
    )


def hook(envelope):
    req, custom = envelope.get("request", {}), phase_file(envelope.get("phase"))
    task = req.get("task_id") or req.get("task_complete")
    if envelope.get("hook") != "task.close" or not custom or not isinstance(task, str):
        return {"result": "not-applicable"}
    caller = envelope["caller"]["identity"]
    try:
        bead = show(task)
    except Refuse:
        # Escalation tasks without a bead are outside this hook.
        return {"result": "not-applicable"}
    try:
        mine = (
            bead.get("issue_type") == "task"
            and "hexide-lite" in (bead.get("labels") or [])
            and under_root(bead, custom["root"])
        )
    except Refuse:
        mine = False
    if not mine:
        # Let other phases' hooks inspect the request.
        return {"result": "not-applicable"}
    try:
        check_bead(bead, caller)
        check_inbox(caller)
        ready = ready_beads("hexide-lite", "--assignee", caller)
        queued = {
            t["task_id"]
            for t in json.loads(
                run("atm", "task", "list", "--as", caller, "--json") or "[]"
            )
        }
        nxt = next(
            (b for b in ready if b["id"] != task and b["id"] not in queued), None
        )  # never assign twice
        checks = [
            b
            for b in ready_beads("qa-check")
            if (b.get("metadata") or {}).get("checks") == task
        ]
        actions = [{"command": "task.close", "request": req}]
        actions += [
            assign_action(envelope, b, custom) for b in ([nxt] if nxt else []) + checks
        ]
    except (Refuse, subprocess.TimeoutExpired, ValueError, KeyError) as e:
        return {"result": "refused", "message": str(e)}
    return {"result": "handled", "atm-action": actions}


if __name__ == "__main__":
    print(json.dumps(hook(json.load(sys.stdin))))
