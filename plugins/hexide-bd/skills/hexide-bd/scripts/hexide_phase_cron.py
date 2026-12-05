"""Hexide-owned phase cron. Copied from atm-bd lite cron; SSOT: site/architecture/hexide-bd-lite/cron.html."""

import copy
import json
import subprocess
import sys
import tomllib
from collections import Counter
from pathlib import Path

from atm_bd import cron, git
from atm_bd.beads import Cache
from atm_bd_types import Refusal

CRON_TIMEOUT_MS = 30000
TIMEOUT_MS = 2500
STAGES = {"dev", "fix", "qa", "review", "land"}


class Snapshot:
    """Keep metadata and shared close planning on the same existing cache snapshot."""

    def __init__(self, native, phase):
        self.native = native
        self.reply = native.list(phase)

    def list(self, phase):
        return self.reply

    def write(self, *args):
        return self.native.write(*args)

    def close(self):
        self.native.close()


def metadata(bead_id, rows):
    chain, seen = [], set()
    while bead_id in rows and bead_id not in seen:
        seen.add(bead_id)
        bead = rows[bead_id]
        chain.append(bead.get("metadata") or {})
        bead_id = next(
            (
                d["depends_on_id"]
                for d in bead.get("dependencies", [])
                if d.get("type") == "parent-child"
            ),
            None,
        )
    merged = {}
    for values in reversed(chain):
        merged.update(values)
    return merged


def decide(rows, tasks, roles, gates, config, templates, land=None):
    """Pure priority-ordered dispatch; missing facts hold work, never pick a replacement."""
    by_id = {row["bead"]["id"]: row["bead"] for row in rows}
    if by_id.get(config["root"], {}).get("status") == "closed" or tasks is None:
        return [], []
    open_tasks = [t for t in tasks if t.get("state") != "complete"]
    counts = Counter(t["assignee"] for t in open_tasks)
    queued = {t.get("bead_id") or t.get("task_id") for t in open_tasks}
    assignments, reports = [], []
    for view in sorted(
        rows, key=lambda v: (v["bead"].get("priority", 2), v["bead"]["id"])
    ):
        bead = view["bead"]
        bid = bead["id"]
        if bead.get("status") != "open" or view["blocked"] or bid in queued:
            continue
        stage = next(
            (
                label[6:]
                for label in bead.get("labels", [])
                if label.startswith("stage:")
            ),
            "",
        )
        if stage not in STAGES:
            continue
        agent = config["lead"] if stage == "land" else bead.get("assignee")
        if agent not in roles:
            reports.append(
                f"{bid}: pour-named assignee {agent!r} unavailable; ask the lead"
            )
            continue
        if (
            agent != "quality-mgr"
            and roles[agent] != "quality-mgr"
            and counts[agent] >= 2
        ):
            continue
        if gates.get(bid) is not True:
            reports.append(
                f"{bid}: wave gate holds: {gates.get(bid, 'facts unavailable')}"
            )
            continue
        values = {
            **metadata(bid, by_id),
            "task_id": bid,
            "lead": config["lead"],
            "phase": config["phase"],
        }
        values["worktree_path"] = values.get("worktree")
        values["retry_limit"] = config.get("retry_limit", "10 tries, 1 minute apart")
        if stage == "land":
            if (
                not land
                or land.get("state") != "passing"
                or land.get("head") != land.get("top_head")
                or not land.get("top_head")
            ):
                reports.append(
                    f"{bid}: LAND held; current top-head CI facts unavailable or not passing"
                )
                continue
            values.update(land)
        template = templates.get(stage)
        if not template:
            reports.append(f"{bid}: {stage} assignment template unavailable")
            continue
        assignments.append(
            {"id": bid, "to": agent, "template": template, "vars": values}
        )
        counts[agent] += 1
        queued.add(bid)
        if len(assignments) == 32:
            break
    return assignments, reports


def action(assignment, envelope, config):
    """Preserve Hexide metadata in ATM's existing template request (copied from old hook)."""
    template = Path(assignment["template"]).resolve()
    values = copy.deepcopy(assignment["vars"])
    if isinstance(values.get("paths"), list):
        values["paths"] = ", ".join(values["paths"])
    request = {
        "home_dir": str(Path.home()),
        "current_dir": str(Path.cwd()),
        "caller_identity": config["lead"],
        "caller_team": envelope["team"],
        "to": {"agent": assignment["to"], "team": envelope["team"]},
        "task_id": assignment["id"],
        "requires_ack": False,
        "dry_run": False,
        "classification": {"category": None, "tags": [], "content_format": None},
        "summary_override": None,
        "message_source": {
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
    }
    return {"command": "task.assign", "as": config["lead"], "request": request}


def command(*args):
    reply = subprocess.run(args, capture_output=True, text=True, timeout=2.5)
    if reply.returncode:
        raise RuntimeError(reply.stderr.strip() or reply.stdout.strip())
    return json.loads(reply.stdout)


def wave_gates(rows, config):
    repo = Path(config.get("external_repo") or Path.cwd()).resolve()
    error = git.dispatch_gate_fetch(repo, phase=config["phase"])
    worktrees = (
        git.dispatch_gate_worktrees(repo, phase=config["phase"])
        if error is None
        else error
    )
    gates = {}
    by_id = {view["bead"]["id"]: view["bead"] for view in rows}
    for bid, bead in by_id.items():
        if bead.get("status") != "open":
            continue
        meta = metadata(bid, by_id)
        if isinstance(worktrees, Refusal):
            gates[bid] = worktrees.message()
            continue
        facts = git.dispatch_gate_facts(
            repo,
            bead.get("branch") or meta.get("branch", ""),
            config.get("integration_branch", ""),
            meta.get("base_commit", ""),
            worktrees,
            phase=config["phase"],
        )
        gates[bid] = (
            facts.message()
            if isinstance(facts, Refusal)
            else facts.blocked_reason(config.get("integration_branch", "")) or True
        )
    return gates


def run(envelope, cache_factory=Cache.for_phase, read=command, gather_gates=wave_gates):
    """Own adapter: one cache snapshot, shared parent closes, reads, then returned ATM actions."""
    cache = None
    try:
        name = envelope["phase"]
        config = tomllib.loads(
            (Path.cwd() / ".atm-bd" / f"phase-{name}.toml").read_text()
        )
        config = {**config, **config.get("plugin", {}), "phase": name}
        cache = cache_factory(name)
        if isinstance(cache, Refusal):
            raise RuntimeError(cache.message())
        cache.cache = Snapshot(cache.cache, name)
        rows = copy.deepcopy(cache.cache.reply["rows"])
        root = next(
            (v["bead"] for v in rows if v["bead"]["id"] == config["root"]), None
        )
        if root is None:
            raise RuntimeError("phase root missing from cache snapshot")
        if envelope["hook"] == "cron.stop":
            return {"stop": root["status"] == "closed"}
        if root["status"] == "closed":
            return {"result": "pass-through"}
        beads = cache.list()
        if isinstance(beads, Refusal):
            raise RuntimeError(beads.message())
        reports, closed = cron.close_pass(cache, beads)
        for view in rows:
            view["blocked"] = [bid for bid in view["blocked"] if bid not in closed]
            if view["bead"]["id"] in closed:
                view["bead"]["status"] = "closed"
        tasks = read("atm", "task", "list", "--all", "--json")
        members = read("atm", "members", "--team", envelope["team"], "--json")[
            "members"
        ]
        roles = {
            m[k]: m["agent_type"]
            for m in members
            for k in ("name", "alias")
            if m.get(k)
        }
        templates = {
            s: str(
                Path(__file__).parents[3]
                / "references"
                / (
                    "dev-assignment.xml.j2"
                    if s in ("dev", "fix")
                    else f"{s}-assignment.xml.j2"
                )
            )
            for s in STAGES
        }
        templates = {s: p for s, p in templates.items() if Path(p).is_file()}
        assignments, held = decide(
            rows, tasks, roles, gather_gates(rows, config), config, templates
        )
        output = [{"kind": "error", "body": r.text} for r in reports]
        output.extend({"kind": "message", "body": text} for text in held)
        reply = {"result": "handled" if assignments else "pass-through"}
        if assignments:
            reply["atm-action"] = [action(a, envelope, config) for a in assignments]
        if output:
            reply["cron-output"] = output
        return reply
    except Exception as error:
        if envelope.get("hook") == "cron.stop":
            return {"stop": False}
        return {
            "result": "pass-through",
            "cron-output": [
                {"kind": "error", "body": str(error) or "cron read failed"}
            ],
        }
    finally:
        if cache is not None and not isinstance(cache, Refusal):
            cache.close_handle()


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin))))
