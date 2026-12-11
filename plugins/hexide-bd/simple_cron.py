"""Two-rule cron from diagrams/cron.yaml; beads read live from bd (Rand 18:44)."""

import json
import subprocess
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).parent / "assets"
AUDIT = "hexide-bd-lite.cron"
OPEN = ("assigned", "active")
BUDGET_S = 28  # one deadline for the whole tick, under CRON_TIMEOUT_MS = 30000


def command(*args, timeout):
    result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{' '.join(args)}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def run(envelope, read=None):
    end = time.monotonic() + BUDGET_S
    read = read or (lambda *a: command(*a, timeout=max(end - time.monotonic(), 0)))
    step = "roster"
    try:
        team, scope = envelope["team"], ("-l", f"phase-{envelope['phase']}")
        scope += ("--exclude-label", "anchor", "-n", "0", "--json")
        tasks = read("atm", "task", "list", "--all", "--team", team, "--json")
        members = read("atm", "members", "--team", team, "--json")["members"]
        open_tasks = [t for t in tasks if t.get("state", "").lower() in OPEN]
        names = [(n, m) for m in members for n in (m.get("name"), m.get("alias")) if n]
        caps = {n: 2 * m.get("extra", {}).get("max_tasks", 1) for n, m in names}
        step = "close"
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
        step, actions = "assign", []
        ready = read("bd", "ready", *scope)
        for bead in sorted(ready, key=lambda b: (b["priority"], b["id"])):
            agent, metadata = bead.get("assignee"), bead.get("metadata") or {}
            skip = "" if agent in caps else "not on the ATM roster"
            skip = skip or ("" if metadata.get("template") else "no template")
            if agent and skip:  # a skip, not a failure: the tick continues
                print(f"cron skip {bead['id']}: {skip}", file=sys.stderr)
            busy = any(t.get("task_id") == bead["id"] for t in open_tasks)
            load = sum(t.get("assignee") == agent for t in open_tasks)
            if not agent or skip or busy or load >= caps[agent]:
                continue
            caller = envelope["caller"]["identity"]
            request: dict = dict(home_dir=str(Path.home()), current_dir=str(Path.cwd()))
            request.update(caller_identity=caller, caller_team=team)
            request.update(to=dict(agent=agent, team=team), task_id=bead["id"])
            request.update(requires_ack=False, dry_run=False, nudge_mode="deferred")
            path = ROOT / metadata["template"]
            source: dict = dict(canonical_template_path=str(path), input_defaults={})
            source.update(canonical_template_root=str(ROOT), var_file_values={})
            source.update(raw_file_bytes=list(path.read_bytes()), environment_values={})
            source["explicit_values"] = {**metadata, "task_id": bead["id"]}
            source["explicit_values"]["assigned_by"] = AUDIT
            request["message_source"] = {"Template": source}
            actions.append({"command": "task.assign", "as": caller, "request": request})
            open_tasks.append(
                dict(task_id=bead["id"], assignee=agent, state="assigned")
            )
        if actions:
            return {"result": "handled", "atm-action": actions}
        return {"result": "pass-through"}
    # a failure ends the tick; ATM logs the failed run and the next tick retries
    except Exception as error:
        print(f"CRON_FAILED step={step}: {error!r}", file=sys.stderr)
        raise SystemExit(1) from error


if __name__ == "__main__":
    envelope = json.load(sys.stdin)
    stop = envelope.get("hook") == "cron.stop"
    print(json.dumps({"stop": False} if stop else run(envelope)))
