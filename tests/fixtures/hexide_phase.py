"""Scratch real-beads phase copied from atm-bd 07cd8d9315b71222e56ce8b912f69b1f04b27ff7.

Source: plugins/atm-bd-lite/tests/test_e2e_real_bd.py:40-88 (Phase),
and e2e_fixtures.py:22-69 (_STUB_ATM, copied as scratch_atm.py.txt).
Adaptation: Hexide's phase template/labels, an explicitly supplied embedded bd,
and a declared child environment. No external Dolt server is contacted.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

PHASE = "hexidesmoke"
ROOT_BEAD = "h51-root"


def command(args, repo, env):
    return subprocess.run(
        args,
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        timeout=120,
        check=False,
    )


class Phase:
    def __init__(self, root, bd, cli, template):
        self.root, self.repo = Path(root), Path(root) / "repo"
        self.repo.mkdir(parents=True)
        bindir = self.root / "bin"
        bindir.mkdir()
        (bindir / "bd").symlink_to(Path(bd).resolve())
        stub = bindir / "atm"
        body = Path(__file__).with_name("scratch_atm.py.txt").read_text()
        stub.write_text(
            f"#!{Path(cli).resolve().with_name('python')}\n"
            + body.replace(
                "__MEMBERS__", repr({"lead": "lead", "dev": "dev", "qa": "qa"})
            )
        )
        stub.chmod(0o755)
        home = self.root / "home"
        home.mkdir()
        self.env = {
            "PATH": os.pathsep.join(
                (str(bindir), str(Path(cli).resolve().parent), os.defpath)
            ),
            "HOME": str(home),
            "USER": os.environ.get("USER", "fixture"),
            "ATM_TEAM": "hexide-smoke-team",
            "ATM_IDENTITY": "lead",
            "BD_NON_INTERACTIVE": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
        }
        help_text = self.checked(["bd", "init", "--help"])
        if "By default, beads uses an embedded Dolt engine" not in help_text:
            raise ValueError(
                "use the atm-bd fixture's embedded-capable bd; server-mode bd is refused"
            )
        self.checked(["git", "init", "-q", "--initial-branch=main"])
        self.bd("init", "--prefix", "h51", "--non-interactive", "--quiet")
        metadata = json.loads((self.repo / ".beads/metadata.json").read_text())
        if metadata.get("dolt_mode") != "embedded":
            raise ValueError(
                "scratch bd selected a server; only embedded Dolt is permitted"
            )
        config = self.repo / ".atm-bd"
        config.mkdir()
        local_template = config / "phase.toml.j2"
        local_template.write_bytes(Path(template).read_bytes())
        values = self.root / "phase-vars.json"
        values.write_text(
            json.dumps(
                {
                    "phase": PHASE,
                    "team": "hexide-smoke-team",
                    "root": ROOT_BEAD,
                    "phase_lead": "lead",
                    "integration_branch": "main",
                }
            )
        )
        self.checked(
            [
                shutil.which("sc-compose"),
                "render",
                "--strict",
                "--file",
                str(local_template),
                "--var-file",
                str(values),
                "--output",
                str(config / f"phase-{PHASE}.toml"),
            ]
        )
        self.create(ROOT_BEAD, "Hexide smoke phase", "epic", "phase")
        self.create("h51-dev", "Hexide smoke dev", "task", "dev", "dev", ROOT_BEAD)
        self.create("h51-qa", "Hexide smoke QA", "task", "qa", "qa", ROOT_BEAD)
        self.bd("dep", "add", "h51-qa", "h51-dev", "--type", "blocks")
        self.checked(["git", "add", ".atm-bd"])
        self.checked(
            [
                "git",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "commit",
                "-qm",
                "scratch Hexide phase",
            ]
        )

    def checked(self, args):
        result = command(args, self.repo, self.env)
        if result.returncode:
            raise RuntimeError(
                json.dumps(
                    {
                        "command": args,
                        "returncode": result.returncode,
                        "stdout": result.stdout,
                        "stderr": result.stderr,
                    }
                )
            )
        return result.stdout

    def bd(self, *args):
        return self.checked(["bd", *args])

    def create(self, bead_id, title, kind, stage, assignee=None, parent=None):
        args = [
            "create",
            title,
            "--id",
            bead_id,
            "--type",
            kind,
            "--labels",
            f"phase-{PHASE},stage:{stage}",
            "--metadata",
            json.dumps({"phase": PHASE}),
        ]
        if assignee:
            args += ["--assignee", assignee]
        self.bd(*args, "--quiet")
        if parent:
            self.bd("update", bead_id, "--parent", parent)
