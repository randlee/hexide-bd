# Hexide phase command smoke check (hxd-ajm.51 / ANC-011)

Run `atm-bd queues`, `console`, and one dry-run `cron` invocation against real,
embedded-Dolt Hexide beads. Every command runs even when an earlier command fails;
the JSON report retains exact argv, stdout, stderr and exit code. Success requires
each command to exit zero and print at least one scratch child bead ID.

The fixture adapts `Phase` from atm-bd commit
`07cd8d9315b71222e56ce8b912f69b1f04b27ff7`,
`plugins/atm-bd-lite/tests/test_e2e_real_bd.py:40-88`. The ATM stub is copied
verbatim from that commit's `plugins/atm-bd-lite/tests/e2e_fixtures.py:22-69`;
only its declared members placeholder is substituted. The adaptation renders the
current Hexide `phase.toml.j2`, creates `h51-root`, `h51-dev`, and `h51-qa`, and uses
an explicitly supplied existing embedded-capable bd. It refuses server-mode bd,
isolates HOME/PATH, substitutes local ATM, and starts no server or daemon. It
never sends real assignments or messages. The timeout bounds a hung subprocess;
no assertion depends on elapsed time, scheduling or a sleep.

## Reproduce

Use an isolated Python 3.11+ environment containing the chosen atm-bd CLI,
PyYAML, and Hexide. The 0.20.2 compatibility probe deliberately installs Hexide
with `--no-deps` because this repository normally requires atm-bd >=0.24.0.
This does not assert that combination is supported. `sc-compose` must be on the
launcher's PATH. No ATM/bd binary install or upgrade is required.

```sh
uv venv --python 3.11 /tmp/hexide-phase-cli
uv pip install --python /tmp/hexide-phase-cli/bin/python atm-bd==0.20.2 PyYAML pytest
uv pip install --python /tmp/hexide-phase-cli/bin/python --no-deps -e .
/tmp/hexide-phase-cli/bin/python tests/run_phase_commands.py \
  --root /tmp/hexide-phase-run-NEW \
  --bd /path/to/existing/embedded-capable/bd \
  --atm-bd /tmp/hexide-phase-cli/bin/atm-bd \
  --output /tmp/hexide-phase-results.json
/tmp/hexide-phase-cli/bin/python -m pytest -q tests/test_phase_commands.py
```

The scratch directory must not exist. It is retained for inspection. The caller
may remove their own scratch directory afterward; there is no server to stop.
Swap `--atm-bd` to the port's CLI in its Python environment and, when needed,
`--phase-template` to the corresponding canonical Hexide template. The selected
CLI's version is recorded. Do not silently substitute another installed CLI or
rewrite Hexide's config to manufacture compatibility.

## Recorded 0.20.2 result

[evidence/hxd-ajm51-atm-bd-0.20.2.json](evidence/hxd-ajm51-atm-bd-0.20.2.json)
contains the exact run, real bead inventory and embedded database metadata.
Queues exits 2; console and cron exit 3. Each rejects the missing old `lead`
key. Hexide's canonical template emits `phase-lead` and `[plugin].root`.
The port and hxd-ajm.44 profile migration must land before rerunning. This is a
recorded failure, not an acceptance pass. The ANC-011 development gate is pending
that successful rerun, and a QA bead must be assigned to and closed by hex-quality.
