"""Field-contract simulation: every field from pour to prompt to close to hook.

Beads live in memory and hold exactly what the real formulas render (sc-compose
through atm_bd.compose preview) plus bd defaults (status, priority) and the beads
the simulated agents create. Prompts are rendered from the real assignment
templates with values taken only from the assigned bead. A simulated agent reads
only fenced JSON from its rendered prompt (plus its ATM task id) and the evidence
it produces, and closes by strictly rendering an existing atm-core close template
(atm-core 9733bc4, unchanged); the hook receives those values as the Template
source's var_file_values, as ATM sends them. The real cron, start hook and close
hooks run; ATM, git and gh replies are controlled. No vars files are written.

A tracker records each field's writer, prompt carrier, close carrier and readers.
The run prints the report; the strict xfail states the minimum contract does not
hold yet and turns into a failure once it does, so the marker gets removed.
"""

import copy
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from test_wave_end_formula import preview, repo  # noqa: E402,F401 - pytest fixture

ATM_CORE = Path(os.environ.get("HEXIDE_ATM_CORE", Path.home() / "github/atm-core"))
ATM_CORE_REV = "9733bc4"
ATM_CORE_TEMPLATES = ".claude/skills/atm-bd-orchestration/templates"
PHASE, TEAM, LEAD = "bo", "t", "lead"
AGENTS = {"dev": "dev", "reviewer": "rev", "quality": "qa", "architect": "arch"}
# Assignment template per bead type, from skills/hexide-bd/SKILL.md L55.
ASSIGNMENT = {
    "dev": "dev-assignment",
    "fix": "dev-assignment",
    "review": "review-assignment",
    "qa": "quality-wave-review-assignment",
    "triage": "architect-triage-assignment",
    "post-mortem": "post-mortem-assignment",
    "final-review": "architect-final-review-assignment",
    "land": "land-assignment",
    "phase-qa": None,
}
# Nearest existing atm-core close template by name; hexide names none (it closes --stdin).
CLOSE = {
    "dev": "dev-complete.md.j2",
    "fix": "fix-complete.md.j2",
    "review": "review-complete.md.j2",
    "triage": "review-complete.md.j2",
    "final-review": "review-complete.md.j2",
    "post-mortem": "review-complete.md.j2",
    "qa": "qa-complete.md.j2",
    "phase-qa": "qa-complete.md.j2",
    "land": None,
}


def header(path):
    text = path.read_text()
    meta = yaml.safe_load(text.split("---", 2)[1]) if text.startswith("---") else {}
    return list(meta.get("required_variables") or []), dict(meta.get("defaults") or {})


def render(path, values):
    """Strict sc-compose render with values on stdin; stderr is kept, never silenced."""
    return subprocess.run(
        [
            "sc-compose",
            "render",
            "--strict",
            "--root",
            str(path.parent),
            "--file",
            str(path),
            "--var-file",
            "/dev/stdin",
        ],
        input=json.dumps(values),
        capture_output=True,
        text=True,
        timeout=60,
    )


def missing_vars(stderr):
    return sorted(set(re.findall(r"missing required variable: (\w+)", stderr)))


def fenced_json(text):
    found = {}
    for block in re.findall(r"```(?:json)?[ \t]*\n(.*?)```", text, re.DOTALL):
        try:
            value = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            found.update(value)
    return found


class Tracker:
    def __init__(self):
        self.rows, self.events = {}, []

    def row(self, kind, field):
        return self.rows.setdefault(
            (kind, field),
            {
                "written": set(),
                "fence": False,
                "prompt": False,
                "template_needs": set(),
                "agent_needs": False,
                "produced": False,
                "sent": set(),
                "read": set(),
            },
        )

    def event(self, text):
        self.events.append(text)


def bead_kind(row):
    ident = row["id"]
    for key, kind in (
        ("hexide_wave_triage", "triage"),
        ("architect_final_review", "final-review"),
        ("post_mortem", "post-mortem"),
        ("phase_review", "phase-qa"),
        ("fixes_re_review", "phase-qa"),
    ):
        if key in ident:
            return kind
    stage = next(
        (l[6:] for l in row.get("labels") or [] if l.startswith("stage:")), None
    )
    return stage or "pour-root"


BEAD_KEYS = {
    "id",
    "title",
    "description",
    "status",
    "priority",
    "assignee",
    "labels",
    "dependencies",
    "metadata",
    "close_reason",
}
# CachedBead fields simple_cron.py actually uses (as tracker field names).
CRON_USES = {
    "task_id",
    "status",
    "priority",
    "labels",
    "assignee",
    "dependencies",
    "prompt",
}


def field_of(path):
    """Map a recorded read path to the tracker's field name; None for container reads."""
    path = path.replace("[].", ".")
    if path in ("metadata", "dependencies"):
        return "dependencies" if path == "dependencies" else None
    if path.startswith("metadata."):
        return path[len("metadata.") :]
    if path == "id":
        return "task_id"
    if path.startswith("labels"):
        return "labels"
    if path.startswith("dependencies"):
        return "dependencies"
    head = path.split(".")[0]
    return path if head in BEAD_KEYS else f"{path} (top-level row key)"


class Rec(dict):
    """A dict that reports every key read, so hook and cron reads are observed, not assumed."""

    def __init__(self, data, on_read, path=""):
        super().__init__(data)
        self._on_read, self._path = on_read, path

    def _wrap(self, key, value):
        path = f"{self._path}{key}"
        if isinstance(value, dict):
            return Rec(value, self._on_read, path + ".")
        if isinstance(value, list):
            return [
                Rec(v, self._on_read, path + "[].") if isinstance(v, dict) else v
                for v in value
            ]
        return value

    def __getitem__(self, key):
        self._on_read(self._path + str(key))
        return self._wrap(key, super().__getitem__(key))

    def get(self, key, default=None):
        self._on_read(self._path + str(key))
        return self._wrap(key, super().__getitem__(key)) if key in self else default


class Beads:
    """In-memory beads: what a pour, bd defaults, agents and cron write; nothing else."""

    def __init__(self, tracker):
        self.rows, self.tracker = {}, tracker

    def create(self, row, writer, defaults=("status", "priority")):
        row = copy.deepcopy(row)
        self.rows[row["id"]] = row
        kind = bead_kind(row)
        for key, value in row.items():
            if key in ("id", "dependencies"):
                continue
            who = "bd default" if key in defaults else writer
            if key == "metadata":
                for meta in value:
                    self.tracker.row(kind, meta)["written"].add(writer)
            else:
                self.tracker.row(kind, key)["written"].add(who)
        self.tracker.row(kind, "task_id")["written"].add(writer)
        for dep in row.get("dependencies", []):
            self.tracker.row(kind, "dependencies")["written"].add(
                f"{writer} ({dep['type']})"
            )

    def blocked(self, ident):
        return [
            d["depends_on_id"]
            for d in self.rows[ident].get("dependencies", [])
            if d["type"] == "blocks"
            and self.rows.get(d["depends_on_id"], {}).get("status") != "closed"
        ]

    def close(self, ident, reason, writer):
        row = self.rows[ident]
        row["status"], row["close_reason"] = "closed", reason
        self.tracker.row(bead_kind(row), "close_reason")["written"].add(writer)

    def recorded(self, row, reader):
        kind = bead_kind(row)

        def on_read(path):
            field = field_of(path)
            if field is None:
                return
            who = reader
            if reader.startswith("cron") and field not in CRON_USES:
                who = "cache adapter only (simple_cron ignores it)"
            self.tracker.row(kind, field)["read"].add(who)

        return Rec(copy.deepcopy(row), on_read)


class NativeCache:
    """bd_cache_rs surface the real hexide Cache adapter calls: list(scope), write, close."""

    def __init__(self, beads):
        self.beads = beads

    def list(self, scope):
        rows = [
            self.beads.recorded(r, "cron (cache adapter)")
            for r in self.beads.rows.values()
            if f"phase-{scope}" in (r.get("labels") or [])
        ]
        for r in rows:
            self.beads.tracker.row(bead_kind(r), "dependencies")["read"].add(
                "cron (open blockers)"
            )
        return {
            "rows": [
                {"bead": r, "blocked": self.beads.blocked(dict.__getitem__(r, "id"))}
                for r in rows
            ]
        }

    def write(self, bead_id, op, args, precondition, key, actor):
        assert op == "close", op
        self.beads.close(bead_id, args["reason"], "cron (parent close)")

    def close(self):
        pass


def pour(
    beads,
    repo,
    name,
    variables,
    *,
    parent=None,
    ref=None,
    relations_vars=None,
    wave=None,
):
    """Store exactly the rendered steps; ids follow compose attach ids or `<root>.<step>`."""
    from atm_bd import relations

    extra = (
        relations(repo[0] / f"formulas/{name}.relations.json", relations_vars)
        if relations_vars
        else []
    )
    graph, steps = preview(
        repo,
        name,
        variables,
        parent=parent,
        extra_relations=extra,
        **({"ref": ref} if ref else {}),
    )
    # The preview fixture's bd fake knows only phase-1/work; unparented pours keep step ids (as SIM does).
    root = parent or ("phase-1" if wave == 1 else f"{name}-w{wave}")
    if not parent:
        beads.create(
            {"id": root, "title": name, "status": "open", "priority": 2}, "bd pour root"
        )
    ids = graph.get("ids") or {}

    def resolve(end):
        if end == "_root":
            return root
        if end.startswith("step:"):
            return ids.get(end[5:]) or end[5:]
        return end.removeprefix("bead:")

    for step_id, step in steps.items():
        ident = ids.get(step_id) or step_id
        row = {k: v for k, v in step.items() if k not in ("id", "needs")}
        row.update(id=ident, status="open", priority=2, dependencies=[])
        beads.create(row, f"pour {name}")
    for edge in graph["edges"]:
        source, target = resolve(edge["from"]), resolve(edge["to"])
        if source in beads.rows:
            beads.rows[source]["dependencies"].append(
                {"type": edge["type"], "depends_on_id": target}
            )
            beads.tracker.row(bead_kind(beads.rows[source]), "dependencies")[
                "written"
            ].add(f"pour {name} ({edge['type']})")
    return {step_id: ids.get(step_id) or step_id for step_id in steps}


def run_simulation(repo, tmp_path, monkeypatch):
    import hexide_hook_io
    import simple_cron
    import task_close_hook_impl as close_hook
    import task_qa_close_hook_impl as qa_hook
    import task_start_hook_impl as start_hook
    from atm_bd_types import Hook
    from hexide_cron_cache import Cache
    from test_hexide_close_dispatch import envelope as close_envelope
    from test_task_start_hook import request as start_request

    root = repo[0]
    (root / ".atm-bd").mkdir(exist_ok=True)
    (root / f".atm-bd/phase-{PHASE}.toml").write_text('external_repo = "."\n')
    templates = tmp_path / "atm-core-templates"
    templates.mkdir()
    for name in sorted({t for t in CLOSE.values() if t}):
        shown = subprocess.run(
            [
                "git",
                "-C",
                str(ATM_CORE),
                "show",
                f"{ATM_CORE_REV}:{ATM_CORE_TEMPLATES}/{name}",
            ],
            capture_output=True,
        )
        if shown.returncode:
            pytest.skip(
                f"atm-core {ATM_CORE_REV} templates unavailable: {shown.stderr.decode()}"
            )
        (templates / name).write_bytes(shown.stdout)

    tracker = Tracker()
    beads = Beads(tracker)
    commits, tasks = set(), []
    monkeypatch.chdir(root)

    def hook_read(reader):
        def read(*args, cwd=None, runner=None):
            if args[:2] == ("bd", "show"):
                row = beads.rows.get(args[2])
                if row is None:
                    raise hexide_hook_io.BeadNotFound(args[2])
                return [beads.recorded(row, reader)]
            if args[:2] == ("atm", "list"):
                return {"bucket_counts": {"unread": 0, "pending_ack": 0}}
            raise AssertionError(args)

        return read

    def envelope_json(reader):
        def loads(text):
            return Rec(
                json.loads(text),
                lambda p: tracker.row("envelope", p)["read"].add(reader),
            )

        return types.SimpleNamespace(loads=loads, dumps=json.dumps)

    monkeypatch.setattr(start_hook, "read", hook_read("task.start hook"))
    monkeypatch.setattr(close_hook, "read", hook_read("task.close hook"))
    monkeypatch.setattr(qa_hook, "read", hook_read("task.close QA hook"))
    monkeypatch.setattr(close_hook, "json", envelope_json("task.close hook"))

    def runner(args, **kwargs):
        args = tuple(args)
        if args[:2] == ("git", "rev-parse"):
            sha = args[-1].split("^")[0]
            return subprocess.CompletedProcess(
                args,
                0 if sha in commits else 1,
                sha + "\n" if sha in commits else "",
                "",
            )
        if args[:2] == ("atm", "send"):
            tracker.event(f"hook warning sent to {args[2]}: {args[3]}")
            return subprocess.CompletedProcess(args, 0, "", "")
        raise AssertionError(args)

    def atm_read(*args):
        if args[1] == "members":
            return {
                "members": [
                    {"name": n, "extra": {"max_tasks": 1}}
                    for n in (*AGENTS.values(), LEAD)
                ]
            }
        return [dict(t) for t in tasks]

    # ---- plan-time pours (lead) -------------------------------------------------
    wave_vars = {
        "phase": PHASE,
        "wave": "1",
        "branch": "wave/1",
        "worktree": str(root / "wave1"),
        "base_commit": "a" * 40,
        "prompt_dir": str(tmp_path / "prompts/wave1"),
        "work": [
            {
                "id": "work",
                "title": "Add parser",
                "description": "Implement module parser.",
                "assignee": AGENTS["dev"],
            }
        ],
    }
    wave1 = pour(beads, repo, "hexide-wave", wave_vars, wave=1)
    wave_root = "phase-1"
    end_vars = {
        "phase": PHASE,
        "wave": "1",
        "branch": "wave/1",
        "prompt_dir": str(tmp_path / "prompts/wave1"),
        "mode": "normal",
        "quality": AGENTS["quality"],
        "reduce": [],
        "base_commit": "a" * 40,
        "frozen_commit": "",
        "reviewer": AGENTS["reviewer"],
        "architect": AGENTS["architect"],
        "report_bead": "quality_wave_review",
    }
    _, end_steps = preview(
        repo, "hexide-wave-end", end_vars, parent=wave_root, extra_relations=[]
    )
    from atm_bd import relations

    edges = [
        e
        for target in end_steps
        if target != "hexide_wave_triage"
        for e in relations(
            root / "formulas/hexide-wave-end.relations.json",
            {"dev_beads": list(wave1.values()), "review_step": target},
        )
    ]
    graph, steps = preview(
        repo, "hexide-wave-end", end_vars, parent=wave_root, extra_relations=edges
    )
    for step_id, step in steps.items():
        row = {k: v for k, v in step.items() if k not in ("id", "needs")}
        row.update(id=graph["ids"][step_id], status="open", priority=2, dependencies=[])
        beads.create(row, "pour hexide-wave-end")
    for edge in graph["edges"]:
        source = edge["from"]
        beads.rows[source]["dependencies"].append(
            {"type": edge["type"], "depends_on_id": edge["to"].removeprefix("bead:")}
        )
        tracker.row(bead_kind(beads.rows[source]), "dependencies")["written"].add(
            f"pour hexide-wave-end ({edge['type']})"
        )
    pour(
        beads,
        repo,
        "hexide-phase-end",
        {
            "phase": PHASE,
            "prompt_dir": str(tmp_path / "prompts/phase-end"),
            "phase_lead": LEAD,
            "quality": AGENTS["quality"],
            "architect": AGENTS["architect"],
        },
        parent=wave_root,
        ref="phase_end",
        relations_vars={"final_wave_beads": list(wave1.values())},
    )
    tracker.event(
        f"plan: poured {len(beads.rows)} beads: " + ", ".join(sorted(beads.rows))
    )

    # ---- agents ------------------------------------------------------------------
    def assignment(row, kind):
        name = ASSIGNMENT.get(kind)
        if not name:
            tracker.event(f"{row['id']}: NO ASSIGNMENT TEMPLATE for bead type {kind}")
            return ""
        path = ROOT / "references" / f"{name}.xml.j2"
        required, defaults = header(path)
        values = {"task_id": row["id"]}
        for var in [*required, *defaults]:
            if var in (row.get("metadata") or {}):
                values[var] = row["metadata"][var]
            elif var in row and var not in ("id", "metadata", "dependencies"):
                values[var] = row[var]
        for var in required:
            tracker.row(kind, var)["template_needs"].add(name)
        for var in values:
            tracker.row(kind, var)["prompt"] = True
            tracker.row(kind, var)["template_needs"].add(
                name
            )  # the template renders it
        done = render(path, values)
        if done.returncode:
            gone = missing_vars(done.stderr)
            tracker.event(
                f"{row['id']}: prompt {name} strict render rc={done.returncode}; bead lacks required {gone}; "
                f"stderr: {done.stderr.strip().splitlines()[0]}"
            )
            values.update({var: f"<<MISSING:{var}>>" for var in gone})
            done = render(path, values)
            listy = re.findall(r"variable (\w+) is consumed as a list", done.stderr)
            if listy:
                values.update({var: [f"<<MISSING:{var}>>"] for var in listy})
                done = render(path, values)
            assert done.returncode == 0, done.stderr
        return done.stdout

    def agent(row, kind, prompt, task_id):
        known = {"task_id": task_id}
        tracker.row(kind, "task_id")["fence"] = (
            True  # delivered by ATM task.assign, not by the prompt
        )
        fence = fenced_json(prompt)
        for key in fence:
            tracker.row(kind, key)["fence"] = True
        known.update(fence)
        if not fence:
            tracker.event(
                f"{task_id}: prompt has no fenced JSON; the agent's only input is its task id"
            )
        produced = {
            "generated_at": datetime.datetime.now(datetime.UTC).isoformat(
                timespec="seconds"
            )
        }
        if kind in ("dev", "fix"):
            for need in (
                "worktree_path",
                "branch",
                "module",
                "paths",
                "commands",
                "stack_bead",
                "title",
                "description",
            ):
                tracker.row(kind, need)["agent_needs"] = True
                if need not in known:
                    tracker.event(
                        f"{task_id}: dev needs {need} to do the work; not in its input"
                    )
            commit = hashlib.sha1(task_id.encode()).hexdigest()
            commits.add(commit)
            produced.update(commit=commit)
            if kind == "fix":
                produced["outcome"] = "fixed"
            stack = beads.rows.get(known.get("stack_bead", ""))
            if stack is None:
                tracker.event(
                    f"{task_id}: STACK: no stack_bead in input and no stage:stack bead exists; "
                    "no lock taken; layer {branch, head, base, pr} not recorded"
                )
                for f in ("layer.branch", "layer.head", "layer.base", "layer.pr"):
                    tracker.row("stack", f)["agent_needs"] = True
            beads.close(row["id"], f"fixed at {commit}", f"{kind} agent")
        elif kind == "qa":
            finding = {
                "id": f"{task_id}.f1",
                "title": "Parser drops trailing token",
                "description": "parser.rs:12 drops the last token.",
                "status": "open",
                "priority": 2,
                "labels": ["stage:finding"],
                "metadata": {"reviewer": AGENTS["reviewer"], "finding_ref": "A-1"},
                "dependencies": [{"type": "parent-child", "depends_on_id": task_id}],
            }
            beads.create(finding, "qa agent (bd create)")
            produced.update(
                verdict="FAIL",
                findings_blocking=0,
                findings_important=1,
                findings_minor=0,
                findings_ceremony=0,
                findings_md=f"- {finding['id']}: {finding['title']}",
                findings=[{"id": finding["id"]}],
            )
            beads.close(row["id"], "qa complete", "qa agent")
        elif kind in ("review", "triage", "final-review", "post-mortem", "phase-qa"):
            produced.update(
                verdict="PASS",
                findings_blocking=0,
                findings_important=0,
                findings_minor=0,
                findings_ceremony=0,
                findings_md="none",
            )
            beads.close(row["id"], "done", f"{kind} agent")
        else:
            beads.close(row["id"], "done", f"{kind} agent")
        for key in produced:
            tracker.row(kind, key)["produced"] = True
        return {**known, **produced}

    def close_task(row, kind, values, agent_name):
        name = CLOSE.get(kind)
        if not name:
            tracker.event(
                f"{row['id']}: NO CLOSE TEMPLATE exists for bead type {kind}; task cannot close by template"
            )
            return "no-template"
        path = templates / name
        required, defaults = header(path)
        variables = set(required) | set(defaults)
        sent = {k: v for k, v in values.items() if k in variables}
        for key in values:
            if key not in variables and tracker.row(kind, key)["produced"]:
                tracker.event(
                    f"{row['id']}: {name} has no variable for produced evidence `{key}`"
                )
        for key in sent:
            tracker.row(kind, key)["sent"].add(name)
        done = render(path, sent)
        if done.returncode:
            tracker.event(
                f"{row['id']}: close {name} strict render rc={done.returncode}; missing {missing_vars(done.stderr)}; "
                f"stderr: {(done.stderr.strip().splitlines() or [''])[0]}"
            )
        payload = close_envelope({"request": "completed"})
        payload["phase"], payload["caller"]["identity"] = PHASE, agent_name
        payload["request"].update(
            task_id=row["id"],
            caller_identity=agent_name,
            message_source={
                "Template": {
                    "canonical_template_path": str(path),
                    "canonical_template_root": str(templates),
                    "raw_file_bytes": list(path.read_bytes()),
                    "input_defaults": {},
                    "var_file_values": sent,
                    "explicit_values": {},
                    "environment_values": {},
                }
            },
        )
        reply = json.loads(close_hook.run(json.dumps(payload), root, runner))
        tracker.event(
            f"{row['id']}: task.close hook -> {reply.get('result')}"
            + (
                f" {reply.get('refusal') or reply.get('message') or json.dumps(reply)[:300]}"
                if reply.get("result") == "refused"
                else ""
            )
        )
        return reply.get("result")

    # ---- cron ticks ----------------------------------------------------------------
    cron_envelope = {"phase": PHASE, "team": TEAM, "caller": {"identity": LEAD}}
    wave2_poured, forced = False, []
    for tick in range(1, 40):
        reply = simple_cron.run(
            cron_envelope, lambda phase: Cache(phase, NativeCache(beads)), atm_read
        )
        actions = reply.get("atm-action", [])
        for action in actions:
            request = action["request"]
            ident, who = request["task_id"], request["to"]["agent"]
            row = beads.rows[ident]
            kind = bead_kind(row)
            tasks.append({"task_id": ident, "assignee": who, "state": "assigned"})
            source = request["message_source"]
            if "File" in source and not Path(source["File"]["path"]).is_file():
                tracker.event(
                    f"tick {tick}: cron assigned {ident} ({kind}) to {who} with File {source['File']['path']}: "
                    "file does not exist (no pre-rendered prompt); harness renders the template from the bead"
                )
            for hook, caller in ((Hook.TASK_ASSIGN, LEAD), (Hook.TASK_START, who)):
                payload = start_request()
                payload.update(
                    hook="task.assign" if hook == Hook.TASK_ASSIGN else "task.start",
                    phase=PHASE,
                )
                payload["caller"]["identity"] = caller
                payload["request"].update(
                    task_id=ident,
                    caller_identity=caller,
                    to={"agent": who, "team": TEAM},
                )
                result = json.loads(
                    start_hook.run(json.dumps(payload), root, runner, hook)
                )
                if result.get("result") != "pass-through":
                    tracker.event(f"{ident}: {payload['hook']} hook -> {result}")
            prompt = assignment(
                beads.recorded(row, "harness assign (bead -> template vars)"), kind
            )
            values = agent(row, kind, prompt, ident)
            result = close_task(row, kind, values, who)
            if result != "handled":
                forced.append(ident)
                tracker.event(
                    f"{ident}: HARNESS-FORCED close of the ATM task so later beads run (hook result {result})"
                )
            for task in tasks:
                if task["task_id"] == ident:
                    task["state"] = "closed"
        triage = next(
            (r for r in beads.rows.values() if bead_kind(r) == "triage"), None
        )
        if not wave2_poured and triage and triage["status"] == "closed":
            findings = [
                r
                for r in beads.rows.values()
                if bead_kind(r) == "finding" and r["status"] != "closed"
            ]
            for f in findings:
                for field in ("title", "description"):
                    tracker.row("finding", field)["read"].add(
                        "lead wave-2 pour (read from the finding bead)"
                    )
            tracker.event(
                f"tick {tick}: triage closed; review-complete carries no finding list, so the lead has no "
                f"passed data for wave 2; harness builds the fix work list from {len(findings)} finding bead(s)"
            )
            work = [
                {
                    "id": f"fix_{i + 1}",
                    "title": f["title"],
                    "description": f["description"],
                    "assignee": AGENTS["dev"],
                    "stage": "fix",
                }
                for i, f in enumerate(findings)
            ]
            pour(
                beads,
                repo,
                "hexide-wave",
                {
                    **wave_vars,
                    "wave": "2",
                    "branch": "wave/2",
                    "prompt_dir": str(tmp_path / "prompts/wave2"),
                    "work": work,
                },
                wave=2,
            )
            tracker.event(
                "wave 2 pour: hexide-wave work items have no field for the finding id; fix->finding link dropped"
            )
            wave2_poured = True
            continue
        if not actions:
            break
    open_beads = sorted(i for i, r in beads.rows.items() if r.get("status") != "closed")
    tracker.event(
        f"end after tick {tick}: open beads {open_beads}; harness-forced task closes {len(forced)}: {forced}"
    )
    return tracker, beads, open_beads


def verdicts(tracker):
    table = {}
    for (kind, field), r in sorted(tracker.rows.items()):
        if kind == "envelope":
            continue
        hooks = {
            x for x in r["read"] if not x.startswith(("harness", "cache adapter only"))
        }
        needed = bool(r["template_needs"] or r["agent_needs"] or hooks)
        if r["produced"] or r["sent"]:
            if not r["sent"]:
                verdict = "DROPPED (no close-template var)"
            elif not hooks:
                verdict = "UNVERIFIED (sent; no hook reads it)"
            else:
                verdict = "complete"
        elif not r["written"]:
            verdict = (
                "DROPPED (no writer)"
                if needed
                else "ADAPTER-ONLY (cache adapter reads it; never written; cron ignores it)"
            )
        elif (r["template_needs"] or r["agent_needs"]) and not r["fence"]:
            verdict = "DROPPED (not in prompt fence)" + (
                " - present in XML text" if r["prompt"] else ""
            )
        elif hooks:
            verdict = "complete"
        else:
            verdict = "CLUTTER (written; nothing reads it)"
        table[(kind, field)] = (r, verdict, hooks)
    return table


def report(tracker, open_beads):
    lines = ["## Run events", ""] + [f"- {e}" for e in tracker.events] + [""]
    table = verdicts(tracker)
    kinds = sorted({k for k, _ in table})
    for kind in kinds:
        lines += [
            f"### {kind}",
            "",
            "| field | written by | fence | XML text | close var | read by | verdict |",
            "|---|---|---|---|---|---|---|",
        ]
        for (k, field), (r, verdict, hooks) in table.items():
            if k == kind:
                lines.append(
                    f"| {field} | {', '.join(sorted(r['written'])) or '-'} | {'yes' if r['fence'] else 'no'} | "
                    f"{'yes' if r['prompt'] else 'no'} | {', '.join(sorted(r['sent'])) or '-'} | "
                    f"{', '.join(sorted(hooks)) or '-'} | {verdict} |"
                )
        lines.append("")
    env_reads = sorted({p for (k, p), r in tracker.rows.items() if k == "envelope"})
    lines += [
        "### close envelope paths the hook read",
        "",
        ", ".join(env_reads) or "none",
        "",
    ]
    counts = {}
    for (kind, _), (_, verdict, _) in table.items():
        counts.setdefault(kind, {}).setdefault(verdict.split(" ")[0], 0)
        counts[kind][verdict.split(" ")[0]] += 1
    lines += [
        "### counts",
        "",
        "```json",
        json.dumps(counts, indent=1, sort_keys=True),
        "```",
    ]
    return "\n".join(lines), table


def test_field_contract_simulation_runs_end_to_end(repo, tmp_path, monkeypatch):
    tracker, beads, open_beads = run_simulation(repo, tmp_path, monkeypatch)
    text, table = report(tracker, open_beads)
    print("\n" + text)
    assert table, "the tracker recorded no fields"
    assert any(kind == "fix" for kind, _ in table), "wave 2 fix never poured"


@pytest.mark.xfail(
    strict=True,
    reason="field-contract gaps found by the simulation; remove when the contract holds",
)
def test_minimum_contract_holds(repo, tmp_path, monkeypatch):
    tracker, _, _ = run_simulation(repo, tmp_path, monkeypatch)
    broken = {
        key: v
        for key, (_, v, _) in verdicts(tracker).items()
        if v.split(" ")[0] in ("DROPPED", "UNVERIFIED", "CLUTTER")
    }
    assert broken == {}
