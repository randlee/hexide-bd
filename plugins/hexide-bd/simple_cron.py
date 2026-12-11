"""Two-rule cron from diagrams/cron.yaml; beads read live from bd (Rand 18:44)."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent / "assets"
AUDIT = "hexide-bd-lite.cron"
OPEN = ("assigned", "active")


def command(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=2.5)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return json.loads(result.stdout)


def run(envelope, read=command):
    try:
        team, scope = envelope["team"], ("-l", f"phase-{envelope['phase']}")
        scope += ("--exclude-label", "anchor", "-n", "0", "--json")
        tasks = read("atm", "task", "list", "--all", "--team", team, "--json")
        members = read("atm", "members", "--team", team, "--json")["members"]
        open_tasks = [t for t in tasks if t.get("state", "").lower() in OPEN]
        caps = {
            name: 2 * m.get("extra", {}).get("max_tasks", 1)
            for m in members
            for name in (m.get("name"), m.get("alias"))
            if name
        }
        types = tomllib.loads((ROOT / "profile.toml").read_text())["close_types"]
        rows = read("bd", "list", "--all", *scope)  # closed children count
        parents = {b.get("parent") for b in rows}
        closed = {b["id"] for b in rows if b["status"] == "closed"}
        while ready := [
            b
            for b in rows
            if b["id"] in parents
            and b.get("issue_type") in types
            and not b.get("assignee")
            and b["id"] not in closed
            and all(c["id"] in closed for c in rows if c.get("parent") == b["id"])
            and all(
                d["depends_on_id"] in closed
                for d in b.get("dependencies") or []
                if d.get("type") == "blocks"
            )
        ]:
            for bead in sorted(ready, key=lambda b: b["id"]):
                read("bd", "close", bead["id"], "--reason", "children closed", "--json")
                closed.add(bead["id"])
        actions = []
        ready = read("bd", "ready", *scope)
        for bead in sorted(ready, key=lambda b: (b["priority"], b["id"])):
            if not (agent := bead.get("assignee")) or (
                any(t.get("task_id") == bead["id"] for t in open_tasks)
                or sum(t.get("assignee") == agent for t in open_tasks)
                >= caps.get(agent, 2)
            ):
                continue
            caller, metadata = (
                envelope["caller"]["identity"],
                bead.get("metadata") or {},
            )
            request: dict = dict(home_dir=str(Path.home()), current_dir=str(Path.cwd()))
            request.update(caller_identity=caller, caller_team=team)
            request.update(to=dict(agent=agent, team=team), task_id=bead["id"])
            request.update(requires_ack=False, dry_run=False, nudge_mode="deferred")
            path = ROOT / metadata["template"]
            source: dict = dict(canonical_template_path=str(path), input_defaults={})
            source.update(canonical_template_root=str(ROOT), var_file_values={})
            source.update(raw_file_bytes=list(path.read_bytes()), environment_values={})
            source["explicit_values"] = {
                **metadata,
                "task_id": bead["id"],
                "assigned_by": AUDIT,
            }
            request["message_source"] = {"Template": source}
            actions.append({"command": "task.assign", "as": caller, "request": request})
            open_tasks.append(
                dict(task_id=bead["id"], assignee=agent, state="assigned")
            )
        if actions:
            return {"result": "handled", "atm-action": actions}
        return {"result": "pass-through"}
    except Exception:  # a failed or timed-out bd call ends the tick; next tick retries
        return {"result": "pass-through"}


if __name__ == "__main__":
    envelope = json.load(sys.stdin)
    stop = envelope.get("hook") == "cron.stop"
    print(json.dumps({"stop": False} if stop else run(envelope)))
