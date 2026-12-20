"""Each invocation owns a fresh native Linux OS-account runtime in /probe tmpfs."""

import json
import os
import pwd
import selectors
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path("/probe")
REPO = ROOT / "repo"


def command(*args, check=True):
    print("COMMAND:", json.dumps(args), flush=True)
    result = subprocess.run(
        args, check=False, cwd=REPO, capture_output=True, text=True, timeout=60
    )
    print(result.stdout + result.stderr, end="", flush=True)
    print("EXIT:", result.returncode, flush=True)
    if check:
        assert result.returncode == 0, args
    return result


def exercise(stage):
    for name in ("home", "tmp", "cache", "repo"):
        (ROOT / name).mkdir()
    (ROOT / "bin").mkdir()
    # The daemon inherits this empty directory now; the blocking shim is added only
    # after setup has finished using the real bd binary.
    os.environ["PATH"] = f"{ROOT / 'bin'}:{os.environ['PATH']}"
    (ROOT / "tmp").chmod(0o700)
    assert pwd.getpwuid(os.geteuid()).pw_dir == str(ROOT / "home")
    command("atm-bd", "--version")
    command("git", "init")
    command("git", "config", "user.name", "E2E probe")
    command("git", "config", "user.email", "probe@example.invalid")
    command("git", "commit", "--allow-empty", "-m", "fixture")
    sha = command("git", "rev-parse", "HEAD").stdout.strip()
    command(
        "bd",
        "init",
        "--prefix",
        "probe",
        "--non-interactive",
        "--skip-hooks",
        "--skip-agents",
    )
    marketplace_sha = "75c276c0ae51f01e2fa4922ede9b154bbb1611b3"
    shutil.copytree(
        "/opt/marketplace",
        ROOT / "home/.cache/atm-bd/marketplace" / marketplace_sha,
    )
    command(
        "atm-bd",
        "install",
        "hexide-bd-lite",
        "--wheel",
        str(next(Path("/opt/wheels").glob("hexide_bd-*.whl"))),
        "--ref",
        marketplace_sha,
    )
    os.mkfifo(ROOT / "blocked-route", 0o600)
    errors = (ROOT / "daemon-stderr.log").open("w")
    # Supported test mode for an isolated, network-disabled OS account; peer transport
    # is outside this test's task-close path: https://github.com/randlee/atm-core/issues/2722.
    daemon = subprocess.Popen(
        ["atm-daemon", "--peer-wire-security", "plaintext-test"],
        cwd=REPO,
        env={**os.environ, "ATM_DAEMON_READY_STDOUT": "1"},
        stdout=subprocess.PIPE,
        stderr=errors,
        text=True,
    )
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(daemon.stdout, selectors.EVENT_READ)
            assert selector.select(timeout=60), "daemon readiness guard expired"
            assert daemon.stdout.readline().strip() == "ATM_DAEMON_READY"
        command("atm", "teams", "add-member", "e2e-probe", "probe", "--json")
        run_closes(stage, sha)
    finally:
        daemon.terminate()
        try:
            daemon.wait(timeout=10)
        except subprocess.TimeoutExpired:
            daemon.kill()
            daemon.wait()
        errors.close()
        print("DAEMON STDERR:", (ROOT / "daemon-stderr.log").read_text(), flush=True)


def run_closes(stage, sha):
    bead = command(
        "bd",
        "create",
        "E2E close",
        "--type",
        "task",
        "--labels",
        f"stage:{stage}",
        "--json",
    )
    task = json.loads(bead.stdout)["id"]
    command("bd", "update", task, "--metadata", '{"phase":"e2e"}')
    command("bd", "close", task, "--reason", f"fixed at {sha}")
    (REPO / ".atm-bd/phase-e2e.toml").write_text(
        'phase="e2e"\nteam="e2e-probe"\nphase-lead="probe"\n[plugin]\nprofile="hexide-bd-lite"\n'
    )
    command("atm", "task", "assign", "probe", "fixture", "--task-id", task)
    command("atm", "task", "start", task)
    # Drain the setup notifications before the hook's real inbox check.
    command("atm", "read", "--all")
    command(
        "atm",
        "hook",
        "register",
        "task.close",
        "--module",
        str(__import__("atm_bd.route_hook", fromlist=["__file__"]).__file__),
        "--phase",
        "e2e",
        "--cwd",
        str(REPO),
        "--json",
    )
    variables = (
        {"fixed": sha}
        if stage == "dev"
        else {"findings": [], "identity": "probe", "team": "e2e-probe"}
    )
    variables["phase"] = "e2e"
    path = ROOT / "vars.json"
    path.write_text(json.dumps(variables))
    template = (
        REPO
        / ".claude/skills/hexide-bd-lite/references"
        / ("dev-fixed.md.j2" if stage == "dev" else "qa-close.md.j2")
    )
    binary = ROOT / "bin"
    binary.mkdir(exist_ok=True)
    fifo, marker = ROOT / "blocked-bd", ROOT / "bd-invocations"
    os.mkfifo(fifo, 0o600)
    shim = binary / "bd"
    shim.write_text(
        "#!/usr/local/bin/python\nfrom pathlib import Path\n"
        f'with Path({str(marker)!r}).open("a") as marker:\n    marker.write("called\\n")\n'
        f"with open({str(fifo)!r}) as fifo:\n    fifo.read()\n"
    )
    shim.chmod(0o755)
    assert shutil.which("bd") == str(shim), (
        "bd shim must be executable and first on PATH"
    )
    close = (
        "atm",
        "task",
        "close",
        task,
        "completed",
        "--template",
        str(template),
        "--vars",
        str(path),
        "--json",
    )

    def timeout_codes():
        retained = ROOT / "home/.atm/logs/atm.log.jsonl"
        return sum(
            (json.loads(line).get("fields") or {}).get("code") == "ATM_HOOK_TIMEOUT"
            for line in retained.read_text().splitlines()
        )

    # A hung profile bead read fails closed before ATM's deadline.
    unavailable = command(*close, check=False)
    assert unavailable.returncode != 0
    assert "CACHE_UNAVAILABLE" in unavailable.stdout + unavailable.stderr
    assert marker.read_text().splitlines() == ["called"]
    shim_source = shim.read_text()
    shim.unlink()
    (ROOT / "probe-enabled").touch()
    route_marker = ROOT / "route-invocations"
    for attempt in range(2):
        before_codes = timeout_codes()
        result = command(*close, check=False)
        assert result.returncode != 0
        if "ATM_HOOK_TIMEOUT" not in result.stdout + result.stderr:
            # ATM 1.7.2 may print HOOK.TIMEOUT even with --json. Its retained
            # structured log records the canonical error code before CLI exit.
            # Remove this fallback when https://github.com/randlee/atm-core/issues/2724 lands.
            assert timeout_codes() > before_codes
            print("RETAINED ERROR CODE: ATM_HOOK_TIMEOUT", flush=True)
        assert route_marker.read_text().splitlines() == ["called"] * (attempt + 1)
    variables["certify"] = f"I certify bead {task} is closed"
    path.write_text(json.dumps(variables))
    shim.write_text(shim_source)
    shim.chmod(0o755)
    before = marker.read_bytes()
    before_route = route_marker.read_bytes()
    command(*close)
    assert marker.read_bytes() == before, "self-certified close invoked bd"
    assert route_marker.read_bytes() == before_route, (
        "certified close took the blocking path"
    )
    print(
        f"PASS {stage}: two ATM_HOOK_TIMEOUT refusals, then self-certified close without bd",
        flush=True,
    )


if __name__ == "__main__":
    exercise(sys.argv[1])
