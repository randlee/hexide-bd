"""ANC-143/145: hexide-phase-collect.py reads only the phase's beads from a large shared database."""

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
    if a[:2] == ["--readonly", "list"]:
        label = a[a.index("-l") + 1]
        print(json.dumps([b for b in db if label in b["labels"]]))
    elif a[0] == "sql":
        print("[]")
    else:
        sys.exit("unexpected bd call: " + " ".join(a))
    """
)


def test_reads_only_phase_beads(tmp_path):
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "plan.toml").write_text('[beads]\nwaves = ["w1"]\n')
    for c in (
        ["init", "-q"],
        ["add", "."],
        ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"],
    ):
        subprocess.run(["git", *c], cwd=repo, check=True)
    phase = [
        {"id": i, "parent": p, "labels": ["phase-h"], "status": "closed"}
        for i, p in (
            ("run-phase-h", None),
            ("w1", "run-phase-h"),
            ("w1.a", "w1"),
            ("w1.a.b", "w1.a"),
        )
    ]
    # The shared database: 10k closed beads of other phases.
    other = [
        {
            "id": f"x{n}",
            "parent": None,
            "labels": [f"phase-o{n % 7}"],
            "status": "closed",
        }
        for n in range(10000)
    ]
    (tmp_path / "db.json").write_text(json.dumps(phase + other))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    (bin_ / "bd").write_text(FAKE_BD)
    (bin_ / "bd").chmod(0o755)
    log = tmp_path / "bd.log"
    env = {
        **os.environ,
        "PATH": f"{bin_}:{os.environ['PATH']}",
        "BD_LOG": str(log),
        "BD_DB": str(tmp_path / "db.json"),
    }
    subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--repo",
            str(repo),
            "--beads",
            str(tmp_path),
            "--phase",
            "h",
            "--plan",
            "docs/plan.toml",
            "--intent",
            "docs/plan.toml",
            "--points",
            "final:HEAD",
            "--out",
            str(tmp_path / "p.json"),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert calls[0] == [
        "--readonly",
        "list",
        "-l",
        "phase-h",
        "--exclude-label",
        "anchor",
        "--all",
        "-n",
        "0",
        "--json",
    ]
    assert [c for c in calls if "list" in c] == calls[:1]
    sql = [c for c in calls if c[0] == "sql"]
    assert len(sql) == 1
    assert "where id in ('run-phase-h','w1','w1.a','w1.a.b')" in sql[0][1]
