"""Hexide phase cron, copied from atm-bd 4385714; SSOT: diagrams/phase-cron.yaml."""

import copy
import json
import subprocess
import sys
import tomllib
from functools import partial
from types import SimpleNamespace
from dataclasses import replace
from pathlib import Path

if __package__:
    from . import hexide_cron_support as cron
    from . import hexide_git_gate as git
    from .hexide_identity import caller_identity
    from .hexide_cron_cache import Cache
    from . import hexide_assignment_retry as retry
    from . import hexide_qa_roster as qa_roster
    from .hexide_prepare_assignment import prepare_assignment
    from .hexide_assignment_store import CacheStore
else:
    import hexide_cron_support as cron
    import hexide_git_gate as git
    from hexide_identity import caller_identity
    from hexide_cron_cache import Cache
    import hexide_assignment_retry as retry
    import hexide_qa_roster as qa_roster
    from hexide_prepare_assignment import prepare_assignment
    from hexide_assignment_store import CacheStore
from atm_bd_types import (
    Refusal,
    Report,
    Assign,
    AssignVars,
    Stage,
    Status,
    TaskFact,
    TaskState,
)

CRON_TIMEOUT_MS = 30000
TIMEOUT_MS = 2500
STAGES = {"dev", "fix", "qa", "review", "land", "stack"}


class Snapshot:
    """Keep metadata and copied close planning on the same existing cache snapshot."""

    def __init__(self, native, phase):
        self.native = native
        self.reply = native.list(phase)

    def list(self, phase):
        return self.reply

    def write(self, *args):
        return self.native.write(*args)

    def close(self):
        self.native.close()


def _escalation_output(item):
    reason = item.get("last_error") or "journal write escalated"
    error = (
        "BEAD_RACED"
        if reason.startswith("BD_CACHE.PRECONDITION:")
        else "CACHE_UNAVAILABLE"
    )
    return {"kind": "error", "body": f"[cache] ({item['bead']}) {error}: {reason}"}


def _pack_output(items):
    """Preserve report text while meeting ATM's 32-item, 65536-byte limits."""
    if len(items) <= 32 and all(
        0 < len(item["body"].encode("utf-8")) <= 65536 for item in items
    ):
        return items
    result = []
    for kind in ("message", "error"):
        remaining = "\n\n".join(
            item["body"] for item in items if item["kind"] == kind
        ).encode("utf-8")
        while remaining:
            body = remaining[:65536].decode("utf-8", errors="ignore")
            if not body:
                raise ValueError("Fix empty cron output and retry.")
            result.append({"kind": kind, "body": body})
            remaining = remaining[len(body.encode("utf-8")) :]
    if len(result) > 32:
        raise ValueError(
            "Reduce cron output to at most 32 messages of 65536 bytes, then retry."
        )
    return result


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


def _gate(bead, by_id, gates, roles, config, land):
    bid = bead.id
    if bead.stage == Stage.LAND:
        if (
            not land
            or land.get("state") != "passing"
            or not land.get("top_head")
            or land.get("head") != land["top_head"]
        ):
            return Report(
                bid,
                "lead",
                bid,
                f"{bid}: LAND held; current top-head CI unavailable or not passing",
            )
    if gates.get(bid) is not True:
        return Report(
            bid,
            "lead",
            bid,
            f"{bid}: wave gate holds: {gates.get(bid, 'facts unavailable')}",
        )
    values = metadata(bid, by_id)
    if values.get(
        "wave_end_role"
    ) == "quality-wave-review" and not qa_roster.quality_installed(
        Path(config.get("external_repo") or Path.cwd())
    ):
        return Report(
            bid, "lead", bid, "atm-bd-orchestration quality-mgr not installed"
        )
    missing = [
        key
        for key in ("worktree", "module", "paths", "commands", "base_commit")
        if not values.get(key)
    ]
    if missing:
        return Report(
            bid,
            "lead",
            bid,
            f"{bid}: missing dispatch metadata {', '.join(missing)}; ask the lead",
        )
    if bead.stage == Stage.QA and "qa" not in roles.values():
        return Report(
            bid, "lead", bid, f"{bid}: no roster member has the qa role; ask the lead"
        )
    if (
        values.get("wave_end_role") == "quality-wave-review"
        and roles.get(bead.assignee) != "qa"
    ):
        return Report(
            bid,
            "lead",
            bid,
            f"{bid}: wave quality assignee must have the qa role; ask the lead",
        )
    if bead.assignee not in roles:
        return Report(
            bid,
            "lead",
            bid,
            f"{bid}: pour-named assignee {bead.assignee!r} unavailable; ask the lead",
        )
    return None


def _build(bead, context, by_id, config, templates, land, specs):
    stage = bead.stage.as_str()
    values = metadata(bead.id, by_id)
    role = values.get("wave_end_role")
    template_key = (
        "architect-triage"
        if role == "triage"
        else "quality-wave-review"
        if role == "quality-wave-review"
        else stage
    )
    template = templates.get(template_key)
    if not template and stage in ("qa", "review"):
        # QA/review are not built until arch-ab supplies the assignment template source.
        return Report(
            bead.id,
            "lead",
            bead.id,
            f"{stage} not built: awaiting template source (arch-ab)",
        )
    if not template:
        return Report(
            bead.id,
            "lead",
            bead.id,
            f"{bead.id}: {stage} assignment template unavailable",
        )
    values = {
        **values,
        "task_id": bead.id,
        "phase_lead": config["phase-lead"],
        "phase": config["phase"],
    }
    if stage == "qa" and role == "quality-wave-review":
        missing_qa = [
            key
            for key in ("wave", "mode", "frozen_commit", "report_bead")
            if not values.get(key)
        ]
        if missing_qa:
            return Report(
                bead.id,
                "lead",
                bead.id,
                f"QA assignment missing {', '.join(missing_qa)}",
            )
        try:
            wave, mode = values["wave"], values["mode"]
            full = (
                qa_roster.repo_reviewers(
                    Path(config.get("external_repo") or Path.cwd())
                )
                if int(wave) == 1 or mode == "aggressive"
                else []
            )
            filers = (
                qa_roster.filing_reviewers(by_id, wave, metadata, bead.id)
                if int(wave) != 1 and mode != "aggressive"
                else []
            )
            values["reviewers"] = qa_roster.select_reviewers(wave, mode, full, filers)
        except (OSError, ValueError, TypeError, KeyError) as error:
            return Report(
                bead.id, "lead", bead.id, f"QA reviewer roster unavailable: {error}"
            )
    values["worktree_path"] = values["worktree"]
    values.setdefault("mode", "normal")
    if not values.get("reduce"):
        values["reduce"] = config.get("reduce", [])
    values["retry_limit"] = config.get("retry_limit", "10 tries, 1 minute apart")
    if stage == "land":
        values.update(land)
    specs[bead.id] = {
        "id": bead.id,
        "to": bead.assignee,
        "template": template,
        "vars": values,
    }
    return Assign(
        bead.id,
        bead.assignee,
        bead.id,
        template,
        AssignVars(bead.id, config["phase"], "hexide"),
    )


def decide(rows, tasks, roles, gates, config, templates, land=None):
    """Copied assign_pass owns readiness/caps; Hexide supplies gates and rich assignment metadata."""
    by_id = {view["bead"]["id"]: view["bead"] for view in rows}
    if by_id.get(config["root"], {}).get("status") == "closed" or tasks is None:
        return [], []
    cache = Cache(
        config["phase"],
        type("Rows", (), {"list": lambda self, phase: {"rows": rows}})(),
    )
    beads = cache.list()
    if isinstance(beads, Refusal):
        return [], [beads.message()]
    beads = [
        replace(b, assignee=config["phase-lead"]) if b.stage == Stage.LAND else b
        for b in beads
    ]
    eligible = {b.id for b in beads if b.stage.as_str() in STAGES - {"stack"}}
    open_tasks = [
        TaskFact(
            t["task_id"],
            t["assignee"],
            TaskState.ACTIVE,
            t.get("bead_id") or t["task_id"],
        )
        for t in tasks
        if t.get("state") != "complete"
    ]
    specs = {}
    actions = cron.assign_pass(
        cache,
        open_tasks,
        partial(
            _build,
            by_id=by_id,
            config=config,
            templates=templates,
            land=land,
            specs=specs,
        ),
        beads=beads,
        uncapped_roles={"qa"},
        agent_roles=roles,
        gate_assign=lambda b: (
            _gate(b, by_id, gates, roles, config, land)
            if b.id in eligible
            else Report(b.id, "skip", b.id, "")
        ),
    )
    assignments = [specs[a.bead_id] for a in actions if isinstance(a, Assign)]
    reports = [a.text for a in actions if isinstance(a, Report) and a.text]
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
        "caller_identity": config["phase-lead"],
        "caller_team": envelope["team"],
        "to": {"agent": assignment["to"], "team": envelope["team"]},
        "task_id": assignment["id"],
        "requires_ack": False,
        "dry_run": False,
        "nudge_mode": "deferred",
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
    return {"command": "task.assign", "as": config["phase-lead"], "request": request}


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


def template_map(root=None):
    root = root or Path(__file__).parent / "references"
    result = {}
    for stage in STAGES | {"architect-triage", "quality-wave-review"}:
        filename = (
            "dev-assignment.xml.j2"
            if stage in ("dev", "fix")
            else f"{stage}-assignment.xml.j2"
        )
        path = root / filename
        if path.is_file():
            result[stage] = str(path)
    return result


def select_attempts(assignments, name):
    state = Path.cwd() / ".atm-bd" / "state" / f"phase-{name}"
    attempts_path = state / "assignment-attempts.json"
    retries_path = state / "assignment-retries.json"
    cursor_path = state / "assignment-cursor.json"
    previous_attempts = retry._read_keys(attempts_path)
    previous_retries = retry._read_keys(retries_path)
    cursor = min(retry._read_keys(cursor_path), default=None)
    candidates = [
        Assign(
            a["id"],
            a["to"],
            a["id"],
            a["template"],
            AssignVars(a["id"], name, "hexide"),
        )
        for a in assignments
    ]
    selected_actions, retries, unconfirmed, selected = retry._assignment_retry_actions(
        candidates, previous_attempts, previous_retries, cursor
    )
    selected_ids = {a.bead_id for a in selected_actions}
    assignments = [a for a in assignments if a["id"] in selected_ids][:32]
    attempted = {a["id"] for a in assignments}
    return assignments, (
        attempts_path,
        retries_path,
        cursor_path,
        previous_attempts,
        previous_retries,
        retries,
        unconfirmed,
        selected,
        attempted,
    )


def prepare_assignments(assignments, rows, config, native):
    from atm_bd_types import Stage

    supported = frozenset({Stage.DEV, Stage.FIX, Stage.QA, Stage.LAND, Stage.REVIEW})
    if not assignments:
        return assignments, []
    store = CacheStore(native, config["phase"])
    phase = SimpleNamespace(
        phase_lead=config["phase-lead"], key=lambda key: config.get(key)
    )
    owner = SimpleNamespace(phase=phase, repo_root=Path.cwd())
    ready, problems = [], []
    for item in assignments:
        result = prepare_assignment(
            store, owner, item["id"], item["to"], config["phase-lead"], stages=supported
        )
        if result is True:
            ready.append(item)
        else:
            problems.append(
                result.message()
                if isinstance(result, Refusal)
                else "bead is not an assignable phase task"
            )
    return ready, problems


def land_facts(rows, config, runner=subprocess.run):
    """Temporary adapter for atm-bd collect_stack/collect_checks until publicly exported."""
    from atm_bd import bead, layer, stack
    from atm_bd_types import Stage, Status

    candidates = [
        view["bead"]
        for view in rows
        if "stage:stack" in (view["bead"].get("labels") or [])
    ]
    if len(candidates) != 1 or not config.get("integration_branch"):
        return {}
    row = candidates[0]
    try:
        metadata = row.get("metadata") or {}
        layers = metadata["layers"]
        ledger = stack(
            [
                layer(x["branch"], x["head"], x["pr"], x.get("base") or None)
                for x in layers
            ]
        )
        source = bead(row["id"], Status.parse(row["status"]), Stage.STACK, stack=ledger)
        if not source.stack or not source.stack.layers:
            return {}
        top = source.stack.layers[-1]
        repo = Path(config.get("external_repo") or Path.cwd())
        suffix = ["--repo", config["repo"]] if config.get("repo") else []
        base = ["gh", "pr", "view", str(top.pr)]
        head_cmd = [*base, "--json", "headRefOid", "--jq", ".headRefOid", *suffix]
        checks_cmd = [
            *base,
            "--json",
            "statusCheckRollup",
            "--jq",
            "[.statusCheckRollup[] | .conclusion // .state // .status]",
            *suffix,
        ]

        def call(cmd):
            result = runner(
                cmd, cwd=repo, capture_output=True, text=True, check=False, timeout=8
            )
            if result.returncode:
                raise ValueError(result.stderr or result.stdout)
            return result.stdout.strip()

        head = call(head_cmd)
        if head.lower() != str(top.head).lower():
            return {}
        checks = json.loads(call(checks_cmd))
        if (
            call(head_cmd).lower() != head.lower()
            or not isinstance(checks, list)
            or any(not isinstance(x, str) for x in checks)
        ):
            return {}
        values = {x.lower() for x in checks}
        failing = {"failure", "error", "cancelled", "timed_out", "action_required"}
        pending = {
            "pending",
            "queued",
            "in_progress",
            "expected",
            "waiting",
            "requested",
            "",
        }
        passing = {"success", "neutral", "skipped"}
        state = (
            "failing"
            if values & failing
            else "pending"
            if values & pending
            else "passing"
            if values and not values - passing
            else "unavailable"
        )
        return {
            "state": state,
            "head": head,
            "top_head": str(top.head),
            "branch": top.branch,
            "pr_number": top.pr,
        }
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return {}


def finish_tick(
    name,
    rows,
    tasks,
    roles,
    config,
    envelope,
    gather_gates,
    reports,
    escalations,
    store,
    land=None,
):
    templates = template_map()
    assignments, held = decide(
        rows, tasks, roles, gather_gates(rows, config), config, templates, land=land
    )
    assignments, problems = prepare_assignments(
        assignments, rows, config, store.cache.native
    )
    held.extend(problems)
    assignments, attempt_state = select_attempts(assignments, name)
    (
        attempts_path,
        retries_path,
        cursor_path,
        previous_attempts,
        previous_retries,
        retries,
        unconfirmed,
        selected,
        attempted,
    ) = attempt_state
    output = [_escalation_output(item) for item in escalations]
    output.extend(
        {
            "kind": "error",
            "body": f"Assignment for {bid} is not confirmed: no open ATM task was found. Check the assignee, template, and ATM action errors; retrying on a later tick.",
        }
        for bid in sorted(unconfirmed)
    )
    output.extend({"kind": "error", "body": r.text} for r in reports)
    output.extend({"kind": "message", "body": text} for text in held)
    reply = {"result": "handled" if assignments else "pass-through"}
    if assignments:
        reply["atm-action"] = [action(a, envelope, config) for a in assignments]
    if output:
        reply["cron-output"] = _pack_output(output)
    for item in escalations:
        store.cache.native.mark_announced(item["seq"])
    if attempted or previous_attempts:
        retry._write_json(attempts_path, sorted(attempted))
    if retries or previous_retries:
        retry._write_json(retries_path, sorted(retries))
    if selected in attempted:
        retry._write_json(cursor_path, [selected])
    return reply


def refresh_phase(cache, name, hook):
    from atm_bd import refresh

    fresh = refresh(cache.cache, name, 4)
    if isinstance(fresh, Refusal):
        raise RuntimeError(fresh.message())
    if fresh:
        return None
    if hook == "cron.stop":
        return {"stop": False}
    return {
        "result": "pass-through",
        "cron-output": [
            {
                "kind": "message",
                "body": "cache sync deferred after 4s; no decisions this tick; next tick retries",
            }
        ],
    }


def _run(
    envelope, cache_factory=Cache.for_phase, read=command, gather_gates=wave_gates
):
    """Own adapter: one cache snapshot, copied parent closes, reads, then returned ATM actions."""
    cache = None
    try:
        name = envelope["phase"]
        config = tomllib.loads(
            (Path.cwd() / ".atm-bd" / f"phase-{name}.toml").read_text()
        )
        config = {
            **config,
            **config.get("plugin", {}),
            "phase": name,
            "phase-lead": config["phase-lead"],
            "integration_branch": config.get("integration_branch") or "",
        }
        cache = cache_factory(name)
        if isinstance(cache, Refusal):
            raise RuntimeError(cache.message())
        escalations, store = [], None
        if envelope["hook"] != "cron.stop":
            store = cache
            escalations = cache.journal_tick()
            if isinstance(escalations, Refusal):
                raise RuntimeError(escalations.message())
        deferred = refresh_phase(cache, name, envelope["hook"])
        if deferred is not None:
            return deferred
        cache.cache = Snapshot(cache.cache, name)
        rows = copy.deepcopy(cache.cache.reply["rows"])
        root = next(
            (v["bead"] for v in rows if v["bead"]["id"] == config["root"]), None
        )
        if root is None:
            raise RuntimeError("phase root missing from cache snapshot")
        if envelope["hook"] == "cron.stop":
            view = cache.cache.native.get(config["root"])
            if view.get("pending", 0):
                return {"stop": False}
            return {"stop": view["row"]["bead"]["status"] == "closed"}
        if root["status"] == "closed":
            output = [_escalation_output(item) for item in escalations]
            reply = {"result": "pass-through"}
            if output:
                reply["cron-output"] = _pack_output(output)
            for item in escalations:
                store.cache.native.mark_announced(item["seq"])
            return reply
        beads = cache.list()
        if isinstance(beads, Refusal):
            raise RuntimeError(beads.message())
        reports, closed = cron.close_pass(cache, beads)
        for view in rows:
            view["blocked"] = [bid for bid in view["blocked"] if bid not in closed]
            if view["bead"]["id"] in closed:
                view["bead"]["status"] = "closed"
        tasks = read(
            "atm", "task", "list", "--all", "--team", envelope["team"], "--json"
        )
        members = read("atm", "members", "--team", envelope["team"], "--json")[
            "members"
        ]
        roles = {
            m[k]: m["agent_type"]
            for m in members
            for k in ("name", "alias")
            if m.get(k)
        }
        return finish_tick(
            name,
            rows,
            tasks,
            roles,
            config,
            envelope,
            gather_gates,
            reports,
            escalations,
            store,
            land_facts(rows, config)
            if any(
                "stage:land" in (view["bead"].get("labels") or [])
                and view["bead"].get("status") == "open"
                for view in rows
            )
            else None,
        )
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


def run(envelope, cache_factory=Cache.for_phase, read=command, gather_gates=wave_gates):
    caller = envelope.get("caller")
    identity = caller.get("identity") if isinstance(caller, dict) else None
    if not isinstance(identity, str) or not identity.strip():
        if envelope.get("hook") == "cron.stop":
            return {"stop": False}
        return {
            "result": "refused",
            "message": "REQUEST_INVALID: caller.identity is required",
        }
    with caller_identity(identity):
        return _run(envelope, cache_factory, read, gather_gates)


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin))))
