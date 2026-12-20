"""Real CLI timeout recovery. Run with DOCKER_CONTEXT=colima on this Mac."""

import hashlib
import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.parametrize("stage", ["dev", "qa"])
def test_real_close_timeout_then_self_certify(stage, staged_source, tmp_path):
    for binary in ("atm", "bd", "docker"):
        if shutil.which(binary) is None:
            pytest.skip(f"real close E2E requires the {binary} binary")
    info = subprocess.run(
        ["docker", "info", "--format", "{{.Architecture}}"],
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if info.returncode:
        pytest.skip(f"real close E2E requires a running Docker engine: {info.stderr}")
    architecture = {"aarch64": "arm64", "arm64": "arm64", "x86_64": "amd64"}[
        info.stdout.strip()
    ]
    fixture = Path(__file__).with_name("fixtures") / "close-timeout-e2e"
    shutil.copy(fixture / "Dockerfile", staged_source / "Dockerfile")
    tag = "hexide-close-e2e:" + hashlib.sha256(str(tmp_path).encode()).hexdigest()[:12]
    try:
        for name, command in (
            (
                "build",
                [
                    "docker",
                    "build",
                    "--platform",
                    f"linux/{architecture}",
                    "--tag",
                    tag,
                    str(staged_source),
                ],
            ),
            (
                stage,
                [
                    "docker",
                    "run",
                    "--rm",
                    "--network",
                    "none",
                    "--read-only",
                    "--tmpfs",
                    "/probe:exec,uid=1000,gid=1000,mode=0700",
                    "--tmpfs",
                    "/var/tmp/atm-ports:mode=1777",
                    tag,
                    "python",
                    "/runner.py",
                    stage,
                ],
            ),
        ):
            result = subprocess.run(
                command, check=False, capture_output=True, text=True, timeout=600
            )
            output = result.stdout + result.stderr
            (tmp_path / f"{name}.log").write_text(output)
            print(output, flush=True)
            assert result.returncode == 0, output
    finally:
        subprocess.run(
            ["docker", "image", "rm", tag], check=False, capture_output=True, timeout=30
        )
