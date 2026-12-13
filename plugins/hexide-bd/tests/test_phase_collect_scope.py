"""ANC-143: hexide-phase-collect.py reads only the phase's beads from a shared database."""

import json, os, subprocess, sys, textwrap
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "references" / "hexide-phase-collect.py"

FAKE_BD = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import json, os, sys
    a = sys.argv[1:]
    with open(os.environ["BD_LOG"], "a") as f:
        f.write(json.dumps(a) + "\\n")
    db = json.load(open(os.environ["BD_DB"]))
    if a[0] == "sql":
        print("[]"); sys.exit(0)
    if "--id" in a:
        ids = a[a.index("--id") + 1].split(",")
        out = [b for b in db if b["id"] in ids]
    elif "--parent" in a:
        out = [b for b in db if b["parent"] == a[a.index("--parent") + 1]]
    else:
        out = db
    print(json.dumps(out))
    """
)


def test_reads_only_phase_beads(tmp_path):
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "plan.toml").write_text('[beads]\nwaves = ["w1"]\n')
    for c in (["init", "-q"], ["add", "."], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
        subprocess.run(["git", *c], cwd=repo, check=True)
    (repo / "docs" / "intent.md").write_text("")
    phase = [{"id": "run-phase-h", "parent": None}, {"id": "w1", "parent": "run-phase-h"},
             {"id": "w1.a", "parent": "w1"}, {"id": "w1.a.b", "parent": "w1.a"}]
    other = [{"id": f"x{n}", "parent": None if n % 10 == 0 else f"x{n - n % 10}"} for n in range(5000)]
    (tmp_path / "db.json").write_text(json.dumps(phase + other))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "bd").write_text(FAKE_BD)
    (bin_ / "bd").chmod(0o755)
    log = tmp_path / "bd.log"
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "BD_LOG": str(log), "BD_DB": str(tmp_path / "db.json")}
    subprocess.run(
        [sys.executable, str(SCRIPT), "--repo", str(repo), "--beads", str(tmp_path), "--phase", "h",
         "--plan", "docs/plan.toml", "--intent", "docs/plan.toml", "--points", "final:HEAD", "--out", str(tmp_path / "p.json")],
        cwd=tmp_path, env=env, capture_output=True, text=True,
    )
    calls = [json.loads(l) for l in log.read_text().splitlines() if json.loads(l)[0] == "list"]
    assert calls[0][-2:] == ["--id", "run-phase-h,w1"]
    assert all("--id" in c or "--parent" in c for c in calls)
    walked = {c[c.index("--parent") + 1] for c in calls if "--parent" in c}
    assert walked == {b["id"] for b in phase}
