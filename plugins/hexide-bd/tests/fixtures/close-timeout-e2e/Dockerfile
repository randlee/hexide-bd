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
for repo, version, name, digest in (*assets[os.environ["TARGETARCH"]], ("randlee/atm-bd", "v0.25.44", "atm_bd-0.25.44.tar.gz", "4c1ec4c63fe4d133241bdfd6fdf8ad809bd552ca1af5bc7807f42822bb860664")):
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
PY
RUN pip install --no-cache-dir /tmp/atm_bd-0.25.44.tar.gz
RUN git init /opt/marketplace && git -C /opt/marketplace remote add origin https://github.com/randlee/synaptic-canvas.git && git -C /opt/marketplace fetch --depth 1 origin 75c276c0ae51f01e2fa4922ede9b154bbb1611b3 && git -C /opt/marketplace checkout --detach FETCH_HEAD
COPY pyproject.toml setup.py LICENSE /src/
COPY plugins /src/plugins
RUN pip install --no-build-isolation --no-deps /src
RUN /usr/sbin/useradd --uid 1000 --home-dir /probe/home --no-create-home probe
COPY plugins/hexide-bd/tests/fixtures/close-timeout-e2e/runner.py /runner.py
ENV HOME=/probe/home ATM_HOME=/probe/home ATM_TEMP=/probe/tmp TMPDIR=/probe/tmp XDG_CACHE_HOME=/probe/cache ATM_IDENTITY=probe ATM_TEAM=e2e-probe PATH=/usr/local/bin:/usr/bin:/bin
USER 1000:1000
WORKDIR /probe
