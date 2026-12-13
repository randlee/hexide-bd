#!/usr/bin/env python3
"""Collect one wave from run-lead's JSON message; commands are injectable."""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

SC_LINT_VERSION = "0.8.9"
LINT = (
    "uvx",
    "--from",
    f"sc-lint=={SC_LINT_VERSION}",
    "python",
    "-m",
    "sc_lint.lint_line_counts",
    "--json",
)
CLASSES = ("real-bug", "spec-gap", "simplification", "churn")
REVIEWERS = ("hexide", "quality-mgr")
REVIEWER_LABELS = {
    "hexide": {
        "reviewer:hexide",
        "reviewer:apyr",
        "reviewer:pyr-trace",
        "reviewer:runs-independent",
    },
    "quality-mgr": {"reviewer:quality-mgr", "reviewer:run-qa"},
}
CLASS_LABELS = {c: {f"class:{c}"} for c in CLASSES}
CLASS_LABELS["real-bug"].add("class:bug")
# Arch-ai / pyr: these findings have no derivable found wave, even where
# older attribution labels remain; do not infer one from the fix or author.
UNATTRIBUTED_FINDINGS = frozenset(
    {
        "run-e0mn.172.42",
        "run-e0mn.171",
        "run-e0mn.161.38",
        "run-e0mn.161.19",
        "run-jqau",
        "run-ql2j.2.2",
        "run-ql2j.2.1",
        "run-gh3i.107",
        "run-e0mn.172.39",
        "run-e0mn.161.44",
        "run-e0mn.161.42",
        "run-e0mn.161.32",
    }
)
START, END = "<!-- wave-table:start -->", "<!-- wave-table:end -->"


def run(argv, *, cwd):
    result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    # sc-lint still supplies valid counts when configured line limits fail.
    if result.returncode and not (tuple(argv) == LINT and result.returncode == 1):
        raise RuntimeError(f"{argv}: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


def line_totals(data):
    totals = {
        kind: {row["crate"]: row[kind] for row in data["crate_totals"]}
        for kind in ("prod", "test")
    }
    for values in totals.values():
        values["total"] = sum(values.values())
    return totals


def line_changes(base, head):
    before = {row["path"]: row for row in base["files"]}
    after = {row["path"]: row for row in head["files"]}
    deleted = moved = new_test = 0
    for path in before.keys() | after.keys():
        fall = max(
            0, before.get(path, {}).get("prod", 0) - after.get(path, {}).get("prod", 0)
        )
        rise = max(
            0, after.get(path, {}).get("test", 0) - before.get(path, {}).get("test", 0)
        )
        transfer = min(fall, rise)
        moved += transfer
        deleted += fall - transfer
        new_test += rise - transfer
    return {"deleted": deleted, "moved_to_test": moved}, new_test


def phase_beads(root, repo, runner):
    """ANC-143: the root bead and its descendants only, never the whole database."""

    def bd_list(*scope):
        argv = ["bd", "list", "--all", "--limit", "0", "--json", *scope]
        return json.loads(runner(argv, cwd=repo))

    beads = {b["id"]: b for b in bd_list("--id", root)}
    todo = list(beads)
    while todo:
        for b in bd_list("--parent", todo.pop()):
            if b["id"] not in beads:
                beads[b["id"]] = b
                todo.append(b["id"])
    return list(beads.values())


def finding_counts(beads, wave, final):
    tagged = f"wave:{wave}"
    findings = {
        b["id"]: b
        for b in beads
        if b["id"] not in UNATTRIBUTED_FINDINGS
        and any(
            labels.intersection(b.get("labels", [])) for labels in CLASS_LABELS.values()
        )
    }
    wave_beads = [b for b in beads if tagged in b.get("labels", [])]
    if not wave_beads:
        raise ValueError(f"no bead carries {tagged}")

    def is_dev(bead):
        labels = bead.get("labels", [])
        return bool({"stage:dev", "stage:fix"}.intersection(labels)) and not any(
            label.startswith("class:") for label in labels
        )

    linked = [
        b["id"]
        for b in wave_beads
        if not any(
            label.startswith(("class:", "stage:")) for label in b.get("labels", [])
        )
        and any(
            link["type"] == "related" and link["depends_on_id"] in findings
            for link in b.get("dependencies", [])
        )
    ]
    if linked:
        raise ValueError(
            f"{tagged} related finding links have unknown dev roles: {', '.join(linked)}; add stage:dev or stage:fix"
        )
    current = [b for b in findings.values() if tagged in b.get("labels", [])]
    counts = {
        reviewer: {
            c: sum(
                bool(REVIEWER_LABELS[reviewer].intersection(b.get("labels", [])))
                and bool(CLASS_LABELS[c].intersection(b["labels"]))
                for b in current
            )
            for c in CLASSES
        }
        for reviewer in REVIEWERS
    }
    counts.update(
        {
            name: sum(label in b.get("labels", []) for b in current)
            for name, label in (
                ("repeated", "repeated"),
                ("blocking", "blocking"),
                ("rejected", "declined"),
            )
        }
    )
    counts["claimed_lines"] = sum(
        (b.get("metadata") or {}).get("claimed_lines", 0)
        for b in current
        if "class:simplification" in b["labels"]
    )
    fixed, churn_devs = set(), set()
    for bead in beads:
        labels = bead.get("labels", [])
        if not is_dev(bead):
            continue
        for link in bead.get("dependencies", []):
            target = link["depends_on_id"]
            if target not in findings:
                continue
            related = link["type"] == "related" and tagged in labels
            if related and "class:churn" in findings[target]["labels"]:
                churn_devs.add(bead["id"])
            child = final and tagged in labels and link["type"] == "parent-child"
            if bead["status"] == "closed" and (related or child):
                fixed.add(target)
    counts.update(fixed=len(fixed), churn_reached_dev=len(churn_devs))
    return counts


def percentage(value, reference):
    return (
        f"{(value - reference) / reference:+.1%}"
        if reference
        else ("0.0%" if not value else "n/a")
    )


def wave_table(waves):
    baseline = json.loads((waves / "baseline.json").read_text())
    files = sorted(waves.glob("wave-*.json"), key=lambda p: int(p.stem.split("-")[-1]))
    header = "| Wave | Head | Prod | Δ prod vs previous wave | Δ prod vs baseline | Test | Real bugs | Spec gaps | Simplif. | Churn | Churn reached dev | Lines claimed / removed |"
    rows = [header, "|" + "---|" * 12]
    prod = baseline["lines"]["prod"]["total"]
    rows.append(
        f"| baseline | {baseline['head']} | {prod} | — | 0.0% | {baseline['lines']['test']['total']} | — | — | — | — | — | — |"
    )
    previous = prod
    for path in files:
        wave = json.loads(path.read_text())
        total, f = wave["lines"]["prod"]["total"], wave["findings"]
        classes = [sum(f[r][c] for r in REVIEWERS) for c in CLASSES]
        cells = [
            str(wave["wave"]) + (" FINAL" if wave["final"] else ""),
            wave["head"],
            total,
            percentage(total, previous),
            percentage(total, prod),
            wave["lines"]["test"]["total"],
            *classes,
            f["churn_reached_dev"],
            f"{f['claimed_lines']} / {wave['prod_drop']['deleted']}",
        ]
        rows.append("| " + " | ".join(map(str, cells)) + " |")
        previous = total
    return "\n\n" + "\n".join(rows) + "\n"


def collect(message, repo, output, runner=run):
    repo, output = Path(repo).resolve(), Path(output)
    wave = message["wave"]
    if type(wave) is not int or wave < 0:
        raise ValueError("wave must be a non-negative integer")
    for key in ("base", "head"):
        if (
            not isinstance(message[key], str)
            or not message[key]
            or message[key].startswith("-")
        ):
            raise ValueError(f"invalid {key} revision")
    if not isinstance(message.get("root"), str) or not message["root"]:
        raise ValueError("root must name the run's root bead")
    if type(message["final"]) is not bool:
        raise ValueError("final must be a boolean")
    waves = output / "waves"
    baseline_path = waves / "baseline.json"
    if not baseline_path.exists() and wave != 0:
        raise ValueError("collect wave 0 first to establish the baseline")
    readme_path = output / "README.md"
    readme = readme_path.read_text()
    if (
        readme.count(START) != 1
        or readme.count(END) != 1
        or readme.index(START) >= readme.index(END)
    ):
        raise ValueError("README must contain one ordered pair of wave-table markers")
    cache = {}

    def lint(sha):
        if sha not in cache:
            with tempfile.TemporaryDirectory(prefix="sc-runtime-collect-") as temp:
                checkout = Path(temp) / "checkout"
                runner(
                    ["git", "worktree", "add", "--detach", str(checkout), sha], cwd=repo
                )
                try:
                    payload = json.loads(runner(list(LINT), cwd=checkout))
                    if not payload.get("ok", False):
                        raise ValueError(f"sc-lint failed: {payload}")
                    cache[sha] = payload["data"]
                finally:
                    runner(
                        ["git", "worktree", "remove", "--force", str(checkout)],
                        cwd=repo,
                    )
        return cache[sha]

    base, head = lint(message["base"]), lint(message["head"])
    beads = phase_beads(message["root"], repo, runner)
    changes, test_lines = line_changes(base, head)
    prs = []
    for number in message["prs"]:
        pr = json.loads(
            runner(
                [
                    "gh",
                    "pr",
                    "view",
                    str(number),
                    "--json",
                    "number,mergeCommit,additions,deletions",
                ],
                cwd=repo,
            )
        )
        if pr["mergeCommit"] is None:
            raise ValueError(f"PR #{number} is not merged")
        prs.append(
            {
                "number": pr["number"],
                "merged_sha": pr["mergeCommit"]["oid"],
                "additions": pr["additions"],
                "deletions": pr["deletions"],
            }
        )
    result = {
        "wave": wave,
        "base": message["base"],
        "head": message["head"],
        "final": message["final"],
        "lines": line_totals(head),
        "findings": finding_counts(beads, wave, message["final"]),
        "prod_drop": changes,
        "new_test_lines": test_lines,
        "prs": prs,
        "countermetrics": {
            key: message.get("countermetrics", {}).get(key)
            for key in ("bench", "integration", "records", "api_removals")
        },
    }
    waves.mkdir(parents=True, exist_ok=True)
    if not baseline_path.exists():
        with baseline_path.open("x") as stream:
            json.dump(
                {"head": message["base"], "lines": line_totals(base)}, stream, indent=2
            )
            stream.write("\n")
    (waves / f"wave-{wave}.json").write_text(json.dumps(result, indent=2) + "\n")
    prefix, rest = readme.split(START)
    _, suffix = rest.split(END)
    readme_path.write_text(prefix + START + wave_table(waves) + END + suffix)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message", type=Path, help="run-lead wave-end JSON file")
    parser.add_argument("--repo", required=True, type=Path, help="sc-runtime checkout")
    args = parser.parse_args()
    collect(json.loads(args.message.read_text()), args.repo, Path(__file__).parent)


if __name__ == "__main__":
    main()
