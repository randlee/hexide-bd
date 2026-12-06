#!/usr/bin/env python3
"""Install local wheels in a fresh venv/repo/HOME; verify installed assets and recorded start registrations."""

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
import venv
from pathlib import Path


class Acceptance:
    def __init__(self, root, env):
        self.root, self.env = root, env
        self.report = {"success": False, "commands": [], "checks": []}

    def run(self, args, cwd):
        result = subprocess.run(
            args,
            cwd=cwd,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        self.report["commands"].append(
            {
                "argv": [str(arg) for arg in args],
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }
        )
        if result.returncode:
            sys.stderr.write(result.stdout)
            sys.stderr.write(result.stderr)
            raise RuntimeError(
                f"command exited {result.returncode}: {shlex.join(map(str, args))}"
            )
        return result.stdout

    def check(self, name, condition):
        self.report["checks"].append({"name": name, "pass": bool(condition)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        required=True,
        help="new scratch directory, retained for inspection",
    )
    parser.add_argument("--atm-bd-wheel", type=Path, required=True)
    parser.add_argument("--hexide-wheel", type=Path, required=True)
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument("--marketplace-checkout", type=Path, required=True)
    parser.add_argument("--marketplace-ref", required=True)
    parser.add_argument(
        "--artifact-note",
        default="",
        help="record test-only wheel provenance without treating it as release evidence",
    )
    args = parser.parse_args()
    if args.root.exists():
        parser.error("--root must not exist")
    if len(args.marketplace_ref) != 40 or any(
        c not in "0123456789abcdef" for c in args.marketplace_ref
    ):
        parser.error("--marketplace-ref must be a full commit SHA")
    root = args.root.resolve()
    root.mkdir(parents=True)
    home, repo, shims = [root / part for part in ("home", "repo", "bin")]
    for directory in (home, repo, shims):
        directory.mkdir()
    python = root / "venv/bin/python"
    env = {
        "HOME": str(home),
        "PATH": os.pathsep.join([str(python.parent), str(shims), os.defpath]),
        "PYTHONNOUSERSITE": "1",
        "PIP_CONFIG_FILE": os.devnull,
        "PIP_NO_INDEX": "1",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": f"url.{args.marketplace_checkout.resolve().as_uri()}.insteadOf",
        "GIT_CONFIG_VALUE_0": "https://github.com/randlee/synaptic-canvas.git",
        "GIT_ALLOW_PROTOCOL": "file",
        "ATM_ACCEPTANCE_LOG": str(root / "atm-commands.jsonl"),
        "ATM_ACCEPTANCE_PHASE": str(root / "acceptance-phase"),
        "ATM_IDENTITY": "acceptance-lead",
    }
    recorder = shims / "record.py"
    recorder.write_text("""import json,os,sys
from pathlib import Path
args=sys.argv[1:]
with Path(os.environ['ATM_ACCEPTANCE_LOG']).open('a') as stream:
    stream.write(json.dumps(args)+'\\n')
if Path(os.environ['ATM_ACCEPTANCE_PHASE']).read_text() == 'install' and args[:2] in (['cron','start'],['cron','register'],['hook','register']):
    print('Acceptance forbids registering runtime work during install',file=sys.stderr)
    sys.exit(91)
print(json.dumps({'members':[{'name':'acceptance-lead','agent_type':'lead'}]}) if args[:1] == ['members'] else '[]' if args[:2] in (['cron','list'],['hook','list']) else '{}')
""")
    atm = shims / "atm"
    atm.write_text(
        f'#!/bin/sh\nexec {shlex.quote(str(python))} {shlex.quote(str(recorder))} "$@"\n'
    )
    atm.chmod(0o755)
    stage = root / "acceptance-phase"
    stage.write_text("install")
    bd = shims / "bd"
    bd.write_text("#!/bin/sh\nprintf '[]\\n'\n")
    bd.chmod(0o755)
    test = Acceptance(root, env)
    try:
        test.report["inputs"] = {
            "wheels": [
                {
                    "path": str(wheel.resolve()),
                    "sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
                }
                for wheel in (args.atm_bd_wheel, args.hexide_wheel)
            ],
            "marketplace_ref": args.marketplace_ref,
            "artifact_note": args.artifact_note,
        }
        venv.EnvBuilder(with_pip=True).create(root / "venv")
        test.run(["git", "init", "-q", str(repo)], root)
        test.run(
            [
                python,
                "-m",
                "pip",
                "install",
                "--no-index",
                "--no-cache-dir",
                "--find-links",
                args.wheelhouse.resolve(),
                args.atm_bd_wheel.resolve(),
                args.hexide_wheel.resolve(),
            ],
            repo,
        )
        cache = test.run(
            [
                python,
                "-c",
                "import importlib.util; print(importlib.util.find_spec('bd_cache_rs') is None)",
            ],
            repo,
        )
        test.check("no bd_cache_rs installed or substituted", cache.strip() == "True")
        test.run(
            [
                python.parent / "atm-bd",
                "install",
                "hexide-bd-lite",
                "--rust",
                "--ref",
                args.marketplace_ref,
            ],
            repo,
        )
        asset_root = Path(
            test.run(
                [
                    python,
                    "-c",
                    "from pathlib import Path; import hexide_bd; "
                    "print(Path(hexide_bd.__file__).parent / 'assets')",
                ],
                repo,
            ).strip()
        )
        import tomllib

        roles = tomllib.loads((asset_root / "roles.toml").read_text())["roles"]
        for role, source in roles.items():
            target = repo / ".hexide-bd-lite" / role / f"{role}-role.md"
            test.check(
                f"role {role}",
                target.is_file()
                and target.read_bytes() == (asset_root / source).read_bytes(),
            )
        installed = tomllib.loads((repo / ".atm-bd/installed.toml").read_text())
        test.check(
            "--rust used pinned marketplace commit",
            installed["languages"]["rust"]["sha"] == args.marketplace_ref,
        )
        base_source = Path(
            test.run(
                [
                    python,
                    "-c",
                    "from pathlib import Path; import atm_bd; print(Path(atm_bd.__file__).parent / 'roles/quality-mgr.md')",
                ],
                repo,
            ).strip()
        )
        base_target = repo / ".atm-bd/base/qa-role.md"
        test.check(
            "shared base QA role is installed",
            base_source.is_file()
            and base_target.is_file()
            and base_source.read_bytes() == base_target.read_bytes(),
        )
        for harness in ("claude", "codex", "cursor"):
            destination = repo / f".{harness}"
            for skill in ("hexide-bd", "hexide-bd-lite"):
                source = asset_root / "skills" / skill / "SKILL.md"
                target = destination / "skills" / skill / "SKILL.md"
                test.check(
                    f"{harness} skill {skill}",
                    target.is_file() and target.read_bytes() == source.read_bytes(),
                )
            for hook in ("task.close.py", "task.assign.py", "task.start.py"):
                relative = Path("skills/hexide-bd-lite/scripts") / hook
                target = destination / relative
                test.check(
                    f"{harness} hook {hook}",
                    target.is_file()
                    and target.read_bytes() == (asset_root / relative).read_bytes(),
                )
            test.check(
                f"{harness} --rust QA agent",
                (destination / "agents/rust-qa-agent.md").is_file(),
            )
            test.check(
                f"{harness} --rust QA supplement",
                (
                    destination / "assets/sc-rust/quality-mgr/quality-mgr.rust.md"
                ).is_file(),
            )
            relative = (
                ".claude/settings.json"
                if harness == "claude"
                else f".{harness}/hooks.json"
            )
            config = home / relative
            document = json.loads(config.read_text()) if config.is_file() else {}
            event = "sessionStart" if harness == "cursor" else "SessionStart"
            entries = document.get("hooks", {}).get(event, [])
            commands = [
                hook.get("command", "")
                for entry in entries
                for hook in entry.get("hooks", [entry])
            ]
            test.check(
                f"{harness} installed session hook",
                any(
                    "session-start" in command and str(python) in command
                    for command in commands
                ),
            )
        log = root / "atm-commands.jsonl"
        calls = (
            [json.loads(line) for line in log.read_text().splitlines()]
            if log.exists()
            else []
        )
        test.report["atm_commands"] = calls
        test.check(
            "install registered no cron or task hook",
            not any(
                call[:2]
                in (["cron", "start"], ["cron", "register"], ["hook", "register"])
                for call in calls
            ),
        )
        phase_file = repo / ".atm-bd" / "phase-acceptance.toml"
        phase_file.write_text(
            'phase = "acceptance"\nteam = "acceptance-team"\n'
            'phase-lead = "acceptance-lead"\n\n[plugin]\n'
            'profile = "hexide-bd-lite"\nroot = "acceptance-root"\n'
        )
        stage.write_text("start")
        test.run([python.parent / "atm-bd", "start", "acceptance"], repo)
        start_calls = [json.loads(line) for line in log.read_text().splitlines()][
            len(calls) :
        ]
        test.report["start_atm_commands"] = start_calls
        registered = {
            call[2]
            for call in start_calls
            if call[:2] == ["hook", "register"] and len(call) > 2
        }
        for hook in ("task.close", "task.assign", "task.start"):
            test.check(f"start registered {hook}", hook in registered)
        test.report["start_cron_policy"] = "unasserted; awaiting owner ruling"
        failed = [check["name"] for check in test.report["checks"] if not check["pass"]]
        test.report["success"] = not failed
        if failed:
            test.report["error"] = {
                "type": "ChecksFailed",
                "message": "; ".join(failed),
            }
    except (
        OSError,
        ValueError,
        AssertionError,
        RuntimeError,
        subprocess.SubprocessError,
    ) as error:
        test.report["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        report = root / "result.json"
        report.write_text(json.dumps(test.report, indent=2) + "\n")
        print(report)
        if test.report.get("error"):
            print(test.report["error"]["message"], file=sys.stderr)
    return int(not test.report["success"])


if __name__ == "__main__":
    sys.exit(main())
