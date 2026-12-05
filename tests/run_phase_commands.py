"""Run queues/console/one cron tick against an isolated real Hexide phase.

Use an embedded-capable bd binary already built by the atm-bd e2e fixture.
The CLI and phase template are explicit so the same probe can use the port.
Every operation's exact output is retained; a failed operation never hides the
remaining operations. This script starts no Dolt or ATM server.
"""

import argparse
import json
import subprocess
from pathlib import Path

from fixtures.hexide_phase import PHASE, Phase, command


def run(phase, cli):
    commands = {
        "queues": [str(cli), "queues", "--phase", PHASE, "--all"],
        "console": [
            str(cli),
            "console",
            "--phase",
            PHASE,
            "--github",
            "off",
            "--no-fetch",
            "--dry-run",
        ],
        "cron": [
            str(cli),
            "cron",
            "--phase",
            PHASE,
            "--github",
            "off",
            "--no-fetch",
            "--dry-run",
        ],
    }
    results = {}
    for name, args in commands.items():
        try:
            result = command(args, phase.repo, phase.env)
            results[name] = {
                "command": args,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        except (OSError, subprocess.TimeoutExpired) as error:
            results[name] = {"command": args, "returncode": None, "error": str(error)}
    for result in results.values():
        result["bead_ids_seen"] = [
            bead for bead in ("h51-dev", "h51-qa") if bead in result.get("stdout", "")
        ]
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, required=True, help="new scratch directory; must not exist"
    )
    parser.add_argument(
        "--bd", type=Path, required=True, help="existing embedded-capable binary"
    )
    parser.add_argument("--atm-bd", type=Path, required=True, dest="cli")
    parser.add_argument(
        "--phase-template",
        type=Path,
        default=Path(__file__).parents[1]
        / "plugins/hexide-bd/references/phase.toml.j2",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.root.exists():
        parser.error("--root must be a new scratch directory")
    phase = Phase(args.root.resolve(), args.bd, args.cli, args.phase_template)
    results = run(phase, args.cli.resolve())
    success = all(
        result["returncode"] == 0 and result["bead_ids_seen"]
        for result in results.values()
    )
    report = {
        "success": success,
        "phase": PHASE,
        "repo": str(phase.repo),
        "cli": str(args.cli.resolve()),
        "cli_version": command(
            [str(args.cli.resolve()), "--version"], phase.repo, phase.env
        ).stdout.strip(),
        "bd_metadata": json.loads((phase.repo / ".beads/metadata.json").read_text()),
        "beads": json.loads(phase.bd("list", "--all", "--json")),
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(args.output)
    return int(not success)


if __name__ == "__main__":
    raise SystemExit(main())
