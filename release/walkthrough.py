"""Probe walk of hexide-bd on atm-bd (bead hxd-l1vs.i_walk-walk), ported from walk25
and walk25b: 42 probe steps, 4 agent probes, a reminder soak across one 15-minute
boundary, then stop, re-close and check the checkout. PATH must resolve the atm-bd."""

import argparse
import datetime as dt
import itertools
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BASE = "0bf49feaa95051901f3ee12fdcf902eff0b1f049"
REFS = ".claude/skills/hexide-bd-lite/references/"
NAMES = ["dev", "ev", "ref", "qa", "own", "inbox", "fa", "cr", "cc", "co", "b1", "b2"]
# walk25.sh steps: "label | op args ;; bd pre-args", "$ bd args", "@helper"; close! no drain
STEPS = """
A1 manual assign of {b2} blocked by open {b1} (expect BEAD_NOT_READY) | assign {b2} {{"task_id":"{b2}","templates":"x","worktree_path":"{repo}","base_commit":"{base}","commands":"none","module":"plugins/hexide-bd","paths":"none","phase_lead":"hex-lead","retry_limit":"1","line_budget":0}} ;; dep add {b2} {b1}
A2 assign with missing vars (expect REQUEST_INVALID) | assign {b1} {{}}
@trigger
@waitq
@blocked
B1 start {dev} as senary (expect TASK_NOT_ASSIGNEE) | start {dev} senary
@startall
C1 dev close, bead open (expect BEAD_NOT_CLOSED) | close {dev} completed dev-fixed {ok}
$ close {dev} --reason probe
@inbox
C2 dev close, unread message from senary (expect INBOX_NOT_CLEAR) | close! {dev} completed dev-fixed {ok}
C3 dev close valid | close {dev} completed dev-fixed {ok}
D1 fixed sha missing (expect FIX_EVIDENCE) | close {ev} completed dev-fixed {{"fixed":"deadbeefdeadbeefdeadbeefdeadbeefdeadbeef"}} ;; close {ev} --reason probe
D2 fixed+declined (expect FIX_EVIDENCE) | close {ev} completed dev-fixed {{"fixed":"{base}","declined":"both"}}
D3 neither (expect FIX_EVIDENCE) | close {ev} completed dev-fixed {{}}
D4 certify names wrong bead (expect refusal) | close {ev} completed dev-fixed {{"fixed":"{base}","certify":"I certify bead hxd-phase-d.1 is closed"}}
D5 valid | close {ev} completed dev-fixed {ok}
E1 refused, own bead in_progress (expect BEAD_STILL_CLAIMED) | close {ref} refused task-refused {{"reason":"walk done"}} ;; update {ref} --status in_progress
E2 refused, own bead open | close {ref} refused task-refused {{"reason":"walk done"}} ;; update {ref} --status open
E3 completed, bead open owned by senary (expect owner-only refusal) | close {own} completed dev-fixed {ok} ;; dep add {own} {b1} ;; update {own} --assignee senary
E4 close own after bead closed | close {own} completed dev-fixed {ok} ;; update {own} --assignee hex-lead ;; close {own} --force --reason probe
F1 qa unpoured (expect FINDINGS_NOT_POURED) | close {qa} completed qa-close {{"identity":"hex-lead","team":"hexide-bd","findings":[{{"id":"hxd-phase-d.9999"}}]}} ;; close {qa} --reason probe
F2 qa not stage:finding (expect refusal) | close {qa} completed qa-close {{"identity":"hex-lead","team":"hexide-bd","findings":[{{"id":"{dev}"}}]}}
F3 qa other phase (expect refusal) | close {qa} completed qa-close {{"identity":"hex-lead","team":"hexide-bd","findings":[{{"id":"hxd-phase-c.51"}}]}}
F4 qa valid | close {qa} completed qa-close {{"identity":"hex-lead","team":"hexide-bd","findings":[{{"id":"hxd-phase-d.56"}}]}}
C4 inbox-probe bead close valid | close {inbox} completed dev-fixed {ok} ;; close {inbox} --reason probe
G1 findings-audit unpoured (expect FINDINGS_NOT_POURED) | close {fa} completed findings-audit-close {{"findings":[{{"id":"hxd-phase-d.9999"}}]}} ;; close {fa} --reason probe
G2 findings-audit not a finding (expect refusal) | close {fa} completed findings-audit-close {{"findings":[{{"id":"{inbox}"}}]}}
G3 findings-audit closed finding .127 valid | close {fa} completed findings-audit-close {{"findings":[{{"id":"hxd-phase-d.127"}}]}}
H1 refused+certify, bead in_progress (expect refusal, no KeyError) | close {cr} refused task-refused {{"reason":"probe","certify":"I certify bead {cr} is closed"}} ;; update {cr} --status in_progress
H2 refused+certify, bead open | close {cr} refused task-refused {{"reason":"probe","certify":"I certify bead {cr} is closed"}} ;; update {cr} --status open
H3 cancelled+certify, bead in_progress (expect refusal) | close {cc} cancelled task-refused {{"reason":"probe","certify":"I certify bead {cc} is closed"}} ;; update {cc} --status in_progress
H4 cancelled+certify, bead open | close {cc} cancelled task-refused {{"reason":"probe","certify":"I certify bead {cc} is closed"}} ;; update {cc} --status open
H5 completed+certify, bead open (certify skips read) | close {co} completed dev-fixed {{"fixed":"166ce752dd9aa621873b426eb0a9717c2aa85ca1","certify":"I certify bead {co} is closed"}}
I1 close chain-a {b1} | close {b1} completed dev-fixed {ok} ;; close {b1} --reason probe
@trigger
@waitb2
I2 start chain-b {b2} (cron pushed it after unblock) | start {b2}
I3 close chain-b | close {b2} completed dev-fixed {ok} ;; close {b2} --reason probe
"""


def now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def sleep_until(t: dt.datetime) -> None:
    while now() < t:
        time.sleep(min(5.0, (t - now()).total_seconds() + 0.1))


class Walk:
    def __init__(self, a: argparse.Namespace) -> None:
        self.ph, self.root, self.repo = a.phase, f"hxd-phase-{a.phase}", Path(a.repo)
        self.d = Path(tempfile.mkdtemp(prefix="walk-"))
        logs = Path.home() / ".config/atm/share/hexide-bd"
        logs.mkdir(parents=True, exist_ok=True)
        self.log = logs / f"walkthrough-{a.version}-atm-bd-{a.atm_bd_version}.txt"
        self.out = self.log.with_suffix(".stdout.txt")
        self.log.write_text("")
        self.tag = f"hexide {a.version} on atm-bd {a.atm_bd_version}"
        self.rc, self.ids, self.rcs = 0, {"repo": str(self.repo), "base": BASE}, []
        self.ids["ok"] = json.dumps({"fixed": BASE})
        self.senary = {**os.environ, "ATM_IDENTITY": "senary"}
        meta = {"template": "references/dev-assignment.xml.j2", "branch": "develop"}
        meta |= {"base_commit": BASE, "module": "plugins/hexide-bd", "phase": a.phase}
        meta |= {"paths": "none", "commands": "none", "line_budget": 0}
        self.meta = json.dumps(meta | {"phase_lead": "hex-lead", "retry_limit": "1"})

    def note(self, s: str) -> None:
        with self.log.open("a") as f:
            f.write(s + "\n")

    def sh(self, *args: str, env: dict | None = None, log: bool = False) -> str:
        kw = {"cwd": self.repo, "capture_output": True, "text": True, "env": env}
        p = subprocess.run(args, check=False, **kw)
        with (self.log if log else self.out).open("a") as f:
            f.write(p.stdout + p.stderr)
        self.rc = p.returncode
        return p.stdout

    def x(self, cmd: str, env: dict | None = None, log: bool = False) -> str:
        return self.sh(*shlex.split(cmd), env=env, log=log)

    def r(self, label: str, cmd: list[str], env: dict | None = None) -> None:
        self.note(f"### {label}")
        s = time.monotonic()
        self.sh(*cmd, env=env, log=True)
        self.note(f"rc={self.rc} wall={time.monotonic() - s:.3f}s")
        self.rcs.append((self.rc, label))

    def v(self, data: dict[str, object]) -> str:
        p = self.d / f"v{len(list(self.d.iterdir()))}.json"
        p.write_text(json.dumps({"phase": self.ph, **data}))
        return str(p)

    def mk(self, name: str, who: str = "hex-lead", desc: str = "Throwaway.") -> str:
        lab = f"phase-{self.ph},probe,stage:dev"
        args = ["-t", "task", "--parent", self.root, "-l", lab, "-a", who, "-d", desc]
        title = f"probe {name}: walkthrough {self.tag}"
        out = self.sh("bd", "create", title, *args, "--metadata", self.meta, "--json")
        return json.loads(out)["id"]

    def drain(self) -> None:
        for _ in range(40):
            m = re.search(r"Unread: (\d+)", self.x("atm read --pending-ack"))
            if m and m.group(1) == "0":
                return
            self.x("atm read --unread-only")

    def waitq(self, *ids: str) -> None:
        n = 0
        for i in range(1, 46):
            listing = self.x("atm task list")
            if (n := sum(f"{x} " in listing for x in ids)) >= len(ids):
                return self.note(f"cron assigned {n}/{len(ids)} after {i * 2}s")
            time.sleep(2)
        self.note(f"cron assigned only {n}/{len(ids)}")

    def status(self, bead: str) -> dict[str, object]:
        x = json.loads(self.x(f"bd show {bead} --json"))
        return x[0] if isinstance(x, list) else x

    def task(self, op: str, t: str, tmpl: str, var: dict) -> list[str]:
        cmd = f"atm task {op} {t} --template {REFS}{tmpl} --vars {self.v(var)}"
        return shlex.split(cmd)

    def start(self, x: str, label: str = "", env: dict | None = None) -> None:
        cmd = self.task("start", x, "task-start.md.j2", {"task_id": x})
        _ = self.r(label, cmd, env) if label else self.sh(*cmd)

    def helper(self, op: str) -> None:
        first11, b2 = [self.ids[n] for n in NAMES[:11]], self.ids["b2"]
        if op == "trigger":
            self.note(f"trigger {now():%H:%M:%S}")
            self.x(f"atm cron trigger --phase {self.ph}")
        elif op in ("waitq", "waitb2"):
            self.waitq(*(first11 if op == "waitq" else [b2]))
        elif op == "startall":
            for x in first11:
                self.start(x, f"B2 start {x}")
        elif op == "inbox":
            self.drain()
            self.x("atm send hex-lead 'walk inbox probe'", env=self.senary)
            time.sleep(1)
            self.note("inbox: " + self.x("atm read --pending-ack")[:200])
        elif op == "blocked":
            rows = json.loads(self.x("atm task list --json") or "[]")
            if isinstance(rows, dict):
                rows = rows.get("tasks", rows.get("rows", []))
            keys, live = ("task_id", "id", "bead_id"), ("assigned", "active")
            hit = [r for r in rows if b2 in [r.get(k) for k in keys]]
            hit = [r for r in hit if r.get("status", r.get("state")) in live]
            bad = f"BAD: cron assigned blocked {b2}: {hit}"
            self.note(bad if hit else f"ok: {b2} not assigned")

    def probes(self) -> None:
        self.x("atm teams update-member hexide-bd hex-lead --max-tasks 30")
        self.ids |= {n: self.mk(n) for n in NAMES}
        probes = [self.ids[n] for n in NAMES]
        self.note("probes: " + " ".join(probes))
        for line in STEPS.strip().format(**self.ids).splitlines():
            if line.startswith("$ "):
                self.x("bd " + line[2:])
            elif line.startswith("@"):
                self.helper(line[1:])
            else:
                label, cmd, *pre = re.split(r" \| | ;; ", line)
                for c in pre:
                    self.x("bd " + c)
                op, t, rest = (cmd.split(" ", 2) + [""])[:3]
                if op == "assign":
                    var = json.loads(rest)
                    tm = "dev-assignment.xml.j2"
                    self.r(label, self.task("assign hex-lead --task-id", t, tm, var))
                elif op == "start":
                    self.start(t, label, self.senary if rest else None)
                else:
                    _ = op == "close" and self.drain()
                    out, tm, var = rest.split(" ", 2)
                    var = json.loads(var)
                    self.r(label, self.task(f"close {t} {out}", "", f"{tm}.md.j2", var))
        gone = {"reason": "probe walk done"}
        for x in probes:
            self.x(f"bd close {x} --force --reason 'probe walk done'")
            self.sh(*self.task(f"close {x} cancelled", "", "task-refused.md.j2", gone))
        left = sum(self.status(x)["status"] != "closed" for x in probes)
        tasks = sum(f"{x} " in self.x("atm task list") for x in probes)
        self.note(f"open probes left: {left}\nopen tasks left: {tasks}")

    def agent_probes(self) -> None:
        desc = "Throwaway: claim, task start, bd close --reason 'probe ok', task close."
        agents = ("senary", "hexad", "hex-quality", "arch-hex")
        ap = [self.mk(f"agent {a} (close reason 'probe ok')", a, desc) for a in agents]
        self.note("--- agent probes " + " ".join(map("=".join, zip(agents, ap))))
        self.helper("trigger")
        for _ in range(60):
            if all(self.status(x)["status"] == "closed" for x in ap):
                break
            time.sleep(5)
        for s in map(self.status, ap):
            keys = ("id", "assignee", "status", "closed_at", "close_reason")
            self.note(" ".join(str(s.get(k)) for k in keys))

    def soak(self) -> tuple[int, int]:
        """Close probes around the next quarter hour >=5 min out; check reminder spacing."""
        t0 = now()
        b = (t0 + dt.timedelta(minutes=5)).replace(second=0, microsecond=0)
        b += dt.timedelta(minutes=-b.minute % 15)
        self.note(f"--- soak from {t0:%FT%TZ}; window {b:%H:%M:%S} +300s")
        probes = [self.mk(f"soak c{i}") for i in (1, 2, 3)]
        self.helper("trigger")
        self.waitq(*probes)
        for x in probes:
            self.start(x)
        ok = {"fixed": BASE}
        for x, at in zip(probes, (-300, 60, 300), strict=True):
            sleep_until(b + dt.timedelta(seconds=at))
            self.x(f"bd close {x} --reason 'probe ok'")
            self.drain()
            s = now()
            self.sh(*self.task(f"close {x} completed", "", "dev-fixed.md.j2", ok))
            self.note(f"CLOSE {x} at {s:%H:%M:%S} rc={self.rc}")
        end = max(b + dt.timedelta(seconds=540), t0 + dt.timedelta(minutes=21))
        sleep_until(end)
        q = f"atm list --all --contains 'run atm-bd queues' --since {t0:%FT%TZ} --json"
        rows = json.loads(self.x(q) or "{}").get("rows", [])
        ts = sorted(dt.datetime.fromisoformat(x["timestamp"]) for x in rows)
        gaps = [(y - x).total_seconds() for x, y in itertools.pairwise([t0, *ts, end])]
        self.note("reminders " + " ".join(f"{t:%FT%T.%fZ}" for t in ts))
        ok = bool(ts) and max(gaps) <= 910 and all(890 <= g for g in gaps[1:-1])
        self.note(f"intervals {gaps[1:-1]}; PASS = >=1 per 15 min, 900+-10s: {ok}")
        return len(ts), int(ok)

    def retry(self, cmd: str) -> None:
        for _ in range(3):
            if (self.x(cmd), self.rc)[1] == 0:
                return
            time.sleep(3)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version", required=True, help="hexide-bd version under test")
    ap.add_argument("--atm-bd-version", required=True, help="atm-bd that PATH resolves")
    ap.add_argument("--phase", default="e", help="closed phase to reopen for the walk")
    ap.add_argument("--repo", default=str(Path.home() / "github/hexide-bd"))
    w = Walk(a := ap.parse_args())
    got = w.x("atm-bd --version").strip()
    if a.atm_bd_version not in got.split():
        sys.exit(f"refusing: atm-bd on PATH is '{got}', not {a.atm_bd_version}")
    before = w.x("git status --porcelain -uno"), w.x("git diff")
    w.note(f"{now():%FT%TZ} walkthrough {w.tag}; atm-bd: {got}")
    w.retry(f"bd reopen {w.root} {w.root}.stack")
    w.x(f"atm-bd start --phase {w.ph}", log=True)
    total = inside = -1
    try:
        w.probes()
        w.agent_probes()
        total, inside = w.soak()
    finally:
        w.x(f"atm-bd stop --phase {w.ph}", log=True)
        w.x("atm teams update-member hexide-bd hex-lead --max-tasks 4")
        rows = [ln.split("\t") for ln in w.x("atm cron list").splitlines()]
        rows = [r for r in rows if r[0] in (w.ph, f"{w.ph}-queues")]
        w.note("--- after stop: " + "; ".join(f"{r[0]} active={r[2]}" for r in rows))
        w.note(f"crons inactive after stop: {all(r[2] == 'false' for r in rows)}")
        w.retry(f"bd close {w.root}.stack {w.root} --reason 're-closed after walk'")
        after = w.x("git status --porcelain -uno"), w.x("git diff")
        w.note(f"checkout unchanged: {before == after}")
    w.note("--- rc table\n" + "\n".join(f"{rc} {label}" for rc, label in w.rcs))
    w.note(f"{now():%FT%TZ} end; {len(w.rcs)} steps; {total} reminders, ok {inside}")
    print(w.log.read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
