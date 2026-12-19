FROM rust:1.100.1-slim-bookworm AS rust
FROM python:3.11-slim
ARG TARGETARCH
RUN apt-get update && apt-get install -y --no-install-recommends git build-essential pkg-config libssl-dev ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=rust /usr/local/rustup /usr/local/rustup
COPY --from=rust /usr/local/cargo /usr/local/cargo
ENV RUSTUP_HOME=/usr/local/rustup CARGO_HOME=/usr/local/cargo PATH=/usr/local/cargo/bin:/usr/local/bin:/usr/bin:/bin
RUN TARGETARCH=${TARGETARCH} python - <<'PY'
import hashlib, os, pathlib, tarfile, urllib.request
assets = {
    "arm64": (
        ("randlee/atm-core", "v1.7.2", "atm_1.7.2_aarch64-unknown-linux-gnu.tar.gz", "e6834c8c4c1c35583367c50e2e7af4c441a7de1c62c0b83c6cd3c3b8dad5b398"),
        ("gastownhall/beads", "v1.3.4", "beads_1.3.4_linux_arm64.tar.gz", "f4ee6eb3ec79bb2d7eb9d717c73efbcb6fa763cc70f726b4d055b72afdd68ad5"),
    ),
    "amd64": (
        ("randlee/atm-core", "v1.7.2", "atm_1.7.2_x86_64-unknown-linux-gnu.tar.gz", "0d94302c7733fd491843cd34e68ac72db52a75a1907f0f2344d2dcaeedae7678"),
        ("gastownhall/beads", "v1.3.4", "beads_1.3.4_linux_amd64.tar.gz", "175c26904bde3ff9168d2282ff6b56f17b17f60c22fa5acb3dacc9fb3465303a"),
    ),
}
for repo, version, name, digest in assets[os.environ["TARGETARCH"]]:
    path = pathlib.Path("/tmp") / name
    urllib.request.urlretrieve(f"https://github.com/{repo}/releases/download/{version}/{name}", path)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name
    if name.startswith(("atm_1.", "beads_")):
        with tarfile.open(path) as archive:
            for member in archive.getmembers():
                if pathlib.PurePosixPath(member.name).name in ("atm", "atm-daemon", "bd") and member.isfile():
                    target = pathlib.Path("/usr/local/bin") / pathlib.PurePosixPath(member.name).name
                    target.write_bytes(archive.extractfile(member).read())
                    target.chmod(0o755)
path = pathlib.Path("/tmp/atm_bd-0.25.50.tar.gz")
urllib.request.urlretrieve('https://files.pythonhosted.org/packages/8f/bc/7b3f54ad866fc65f961b38a14651339c847ad59327dd228718a77fba7ee9/atm_bd-0.25.50.tar.gz', path)
assert hashlib.sha256(path.read_bytes()).hexdigest() == 'd48539fecdb5c0f22f92dda9547f754fd6ad5f5b968219190987133f284241b2', path.name
PY
RUN pip wheel --no-cache-dir --wheel-dir /opt/wheels /tmp/atm_bd-0.25.50.tar.gz && pip install --no-index --find-links /opt/wheels atm-bd==0.25.50
RUN git init /opt/marketplace && git -C /opt/marketplace remote add origin https://github.com/randlee/synaptic-canvas.git && git -C /opt/marketplace fetch --depth 1 origin 75c276c0ae51f01e2fa4922ede9b154bbb1611b3 && git -C /opt/marketplace checkout --detach FETCH_HEAD
COPY pyproject.toml setup.py LICENSE /src/
COPY plugins /src/plugins
# Test-only profile rows block after native handover; shipped source is untouched.
RUN python - <<'PYCODE'
from pathlib import Path
assets = Path("/src/plugins/hexide-bd-lite/assets")
manifest = assets / "profile.toml"
text = manifest.read_text().replace("scripts/task.close.py", "scripts/probe.close.py")
scripts = assets / "skills/hexide-bd-lite/scripts"
(scripts / "probe.close.py").write_text(
    "import runpy\nfrom pathlib import Path\n"
    "actual = runpy.run_path(str(Path(__file__).with_name('task.close.py')))['run']\n"
    "def run(req, variables):\n"
    "    if not variables.certify and Path('/probe/probe-enabled').exists():\n"
    "        with Path('/probe/route-invocations').open('a') as marker:\n"
    "            marker.write('called\\n')\n"
    "        with open('/probe/blocked-route') as fifo:\n"
    "            fifo.read()\n"
    "    return actual(req, variables)\n"
)
manifest.write_text(text)
PYCODE
RUN pip wheel --no-build-isolation --no-deps --wheel-dir /opt/wheels /src && pip install --no-index --find-links /opt/wheels /opt/wheels/hexide_bd-*.whl
RUN /usr/sbin/useradd --uid 1000 --home-dir /probe/home --no-create-home probe
COPY plugins/hexide-bd/tests/fixtures/close-timeout-e2e/runner.py /runner.py
ENV PIP_FIND_LINKS=/opt/wheels PIP_NO_INDEX=1
ENV HOME=/probe/home ATM_HOME=/probe/home ATM_TEMP=/probe/tmp TMPDIR=/probe/tmp XDG_CACHE_HOME=/probe/cache ATM_IDENTITY=probe ATM_TEAM=e2e-probe PATH=/usr/local/bin:/usr/bin:/bin
USER 1000:1000
WORKDIR /probe
