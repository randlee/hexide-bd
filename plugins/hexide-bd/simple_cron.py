"""Two-rule cron from diagrams/cron.yaml."""

import json
import subprocess
import sys
import tomllib
from pathlib import Path

from atm_bd_types import Refusal, Status

if __package__:
    from .hexide_cron_cache import Cache
else:
    from hexide_cron_cache import Cache

ROOT = Path(__file__).parent / "assets"
AUDIT = "hexide-bd-lite.cron"
OPEN = ("assigned", "active")


def command(*args):
    result = subprocess.run(args, capture_output=True, text=True, timeout=2.5)
    if result.returncode:
        raise RuntimeError(result.stderr)
    return json.loads(result.stdout)


def run(envelope, cache_factory=Cache.for_phase, read=command):
    cache = None
    try:
        cache = cache_factory(envelope["phase"])
        if isinstance(cache, Refusal) or isinstance(beads := cache.list(), Refusal):
            return {"result": "pass-through"}
        team = envelope["team"]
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
        by_id = {b.id: b for b in beads}
        owners = [p for b in beads if (p := by_id.get(b.parent_id))]
        parents = {p.id for p in owners if p.issue_type in types and not p.assignee}
        closed = {b.id for b in beads if b.status == Status.CLOSED}
        attempted = set()
        while ready := [
            b
            for b in beads
            if b.id in parents
            and b.id not in closed | attempted
            and all(c.id in closed for c in beads if c.parent_id == b.id)
            and all(blocker in closed for blocker in b.open_blockers)
        ]:
            for bead in sorted(ready, key=lambda b: b.id):
                attempted.add(bead.id)
                if not isinstance(cache.close(bead), Refusal):
                    closed.add(bead.id)
        actions = []
        for bead in sorted(beads, key=lambda b: (b.priority, b.id)):
            if not (agent := bead.assignee) or (
                bead.status != Status.OPEN
                or bead.id in closed
                or any(b not in closed for b in bead.open_blockers)
                or any(t.get("task_id") == bead.id for t in open_tasks)
                or sum(t.get("assignee") == agent for t in open_tasks)
                >= caps.get(agent, 2)
            ):
                continue
            caller = envelope["caller"]["identity"]
            request: dict = dict(home_dir=str(Path.home()), current_dir=str(Path.cwd()))
            request.update(caller_identity=caller, caller_team=envelope["team"])
            request.update(to=dict(agent=agent, team=team), task_id=bead.id)
            request.update(requires_ack=False, dry_run=False, nudge_mode="deferred")
            path, values = ROOT / bead.template, {**bead.metadata, "task_id": bead.id}
            source: dict = dict(canonical_template_path=str(path), input_defaults={})
            source.update(canonical_template_root=str(ROOT), var_file_values={})
            source.update(raw_file_bytes=list(path.read_bytes()), environment_values={})
            source["explicit_values"] = {**values, "assigned_by": AUDIT}
            request["message_source"] = {"Template": source}
            actions.append({"command": "task.assign", "as": caller, "request": request})
            open_tasks.append(dict(task_id=bead.id, assignee=agent, state="assigned"))
        if actions:
            return {"result": "handled", "atm-action": actions}
        return {"result": "pass-through"}
    except Exception:
        return {"result": "pass-through"}
    finally:
        if cache is not None and not isinstance(cache, Refusal):
            cache.close_handle()


if __name__ == "__main__":
    envelope = json.load(sys.stdin)
    stop = envelope.get("hook") == "cron.stop"
    print(json.dumps({"stop": False} if stop else run(envelope)))
