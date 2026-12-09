#!/usr/bin/env python3
"""Shared local/CI diagram check; semantic failures must produce a failing exit."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

RAPTOR_SHA = "edbf80f8f7b24dda3edfe1244c65f5ab113a2413"
RECORDS = ("ADR-HXB-0003", "ADR-HXB-0004", "ADR-HXB-0005", "ADR-HXB-0006")


def verdict(envelope, dry_run=False):
    if not envelope.get("success"):
        return 2
    data = envelope.get("data", {})
    if data.get("not_judged"):
        return 2
    if dry_run:
        return 0 if data.get("items", 0) else 2
    records = data.get("records", [])
    if {record.get("id") for record in records} != set(RECORDS):
        return 2
    return (
        0
        if not data.get("failed")
        and all(record.get("pass") is True for record in records)
        else 1
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raptor-root", type=Path, required=True)
    parser.add_argument("--project", default="hexide-bd")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--answers-file", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    raptor = args.raptor_root.resolve()
    actual = subprocess.check_output(
        ["git", "-C", str(raptor), "rev-parse", "HEAD"], text=True
    ).strip()
    if actual != RAPTOR_SHA:
        parser.error(f"Raptor source must be pinned to {RAPTOR_SHA}; got {actual}")
    executable = raptor / "target/debug/raptor"
    lock = json.loads((root / ".sc/judge-jev/install-lock.json").read_text())
    if lock["version"] != "0.12.12":
        parser.error("expected installer-owned judge-jev 0.12.12")
    with tempfile.TemporaryDirectory(prefix="hexide-diagram-check-") as temporary:
        database = str(Path(temporary) / "records.db")
        commands = [
            [
                str(raptor / ".venv/bin/python"),
                str(raptor / "scripts/repo_import.py"),
                "--project-root",
                str(root),
                "--db",
                database,
            ],
            [
                str(executable),
                "implements",
                "validate",
                "--db",
                database,
                "--repo-root",
                str(root),
            ],
            [
                str(executable),
                "implements",
                "matches",
                "--db",
                database,
                "--repo-root",
                str(root),
                "--commit",
                "HEAD",
            ],
        ]
        for command in commands:
            subprocess.run(command, cwd=root, check=True, stdout=sys.stderr)
        command = [
            "uv",
            "run",
            "--script",
            str(root / ".codex/skills/judge-jev/scripts/jev_judge.py"),
            "implements",
        ]
        for record in RECORDS:
            command.extend(["--adr", record])
        command.extend(
            [
                "--db",
                database,
                "--checkout",
                f"urn:raptor:repo:hexide-bd={root}",
                "--records-root",
                str(root),
                "--raptor",
                str(executable),
                "--project",
                args.project,
            ]
        )
        if args.dry_run:
            command.append("--dry-run")
        if args.answers_file:
            command.extend(["--answers-file", str(args.answers_file.resolve())])
        result = subprocess.run(
            command, cwd=root, capture_output=True, text=True, check=False
        )
        sys.stderr.write(result.stderr)
        sys.stdout.write(result.stdout)
        if result.returncode:
            return 2
        return verdict(json.loads(result.stdout), args.dry_run)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(2)
