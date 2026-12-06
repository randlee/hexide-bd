"""Two-rule cron from diagrams/cron.yaml."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atm_bd_types import Refusal, Status
from hexide_cron_cache import Cache


def command(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=2.5)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return json.loads(result.stdout)


def run(envelope, cache_factory=Cache.for_phase, read=command):
    cache = None
    try:
        cache = cache_factory(envelope["phase"])
        if isinstance(cache, Refusal):
            return {"result": "pass-through"}
        beads = cache.list()
        if isinstance(beads, Refusal):
            return {"result": "pass-through"}
        team = envelope["team"]
        tasks = read("atm", "task", "list", "--all", "--team", team, "--json")
        members = read("atm", "members", "--team", team, "--json")["members"]
        open_tasks = [
            t for t in tasks if t.get("state", "").lower() in ("assigned", "active")
        ]
        caps = {
            name: 2 * m.get("extra", {}).get("max_tasks", 1)
            for m in members
            for name in (m.get("name"), m.get("alias"))
            if name
        }
        by_id = {b.id: b for b in beads}
        parents = {b.parent_id for b in beads if b.parent_id in by_id}
        closed = {b.id for b in beads if b.status == Status.CLOSED}
        attempted = set()
        while True:
            ready = [
                b
                for b in beads
                if b.id in parents
                and b.id not in closed | attempted
                and all(c.id in closed for c in beads if c.parent_id == b.id)
                and all(blocker in closed for blocker in b.open_blockers)
            ]
            if not ready:
                break
            for bead in sorted(ready, key=lambda b: b.id):
                attempted.add(bead.id)
                if not isinstance(cache.close(bead), Refusal):
                    closed.add(bead.id)
        actions = []
        for bead in sorted(beads, key=lambda b: (b.priority, b.id)):
            if bead.status != Status.OPEN or bead.id in closed or not bead.assignee:
                continue
            if any(b not in closed for b in bead.open_blockers):
                continue
            if any(t.get("task_id") == bead.id for t in open_tasks):
                continue
            agent = bead.assignee
            if sum(t.get("assignee") == agent for t in open_tasks) >= caps.get(
                agent, 2
            ):
                continue
            caller = envelope["caller"]["identity"]
            request = dict(home_dir=str(Path.home()), current_dir=str(Path.cwd()))
            request.update(caller_identity=caller, caller_team=envelope["team"])
            request.update(
                to={"agent": agent, "team": envelope["team"]}, task_id=bead.id
            )
            request.update(requires_ack=False, dry_run=False, nudge_mode="deferred")
            request.update(
                classification=dict(category=None, tags=[], content_format=None)
            )
            request.update(summary_override=None, message_source={"Inline": ""})
            actions.append({"command": "task.assign", "as": caller, "request": request})
            open_tasks.append(
                {"task_id": bead.id, "assignee": agent, "state": "assigned"}
            )
        if actions:
            return {"result": "handled", "atm-action": actions}
        return {"result": "pass-through"}
    except Exception:
        return {"result": "pass-through"}
    finally:
        if cache is not None and not isinstance(cache, Refusal):
            cache.close_handle()


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin))))
