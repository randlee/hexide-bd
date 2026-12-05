# Diagram implementation check draft

The shared runner is `scripts/diagram-check/check.py`. It imports records and
pointers with Raptor, validates symbols, generates matches at HEAD, and calls
judge-jev implements for ADR-HXB-0003/0004/0005. It converts a negative semantic
verdict to exit 1 (judge-jev itself returns 0 for a valid negative judgment).
Tool errors, missing records, and unjudged records exit 2. Only complete
positive judgments exit 0. `--dry-run` checks extraction without claiming a
semantic pass. `--answers-file` supports offline plumbing replays.

```sh
python3 scripts/diagram-check/check.py --raptor-root /path/to/raptor --dry-run
python3 scripts/diagram-check/check.py --raptor-root /path/to/raptor
```

Pins: judge-jev installer 0.12.6 from judge-jev commit
563fcf8ff135770f8ad924c5b4cfd4d912056417; Raptor
edbf80f8f7b24dda3edfe1244c65f5ab113a2413 (hot-path-touch). The runner checks
both the install-lock version and Raptor source HEAD. Build Raptor's debug
binary and Python environment from that checkout; no global installation.

The renderer now emits rectangular quoted nodes, separate edges, and style
lines, with identifier hyphens rendered as underscores. YAML data and graph
labels/edges are preserved. The old generated stadium, diamonds, classDef,
and hyphenated identifiers were refused by judge-jev 0.12.6 before judging.
The new three-record dry-run extracts 118 statement/edge items.

## Pending decisions from Rand

1. Approve unreleased Raptor SHA and judge-jev 0.12.6 acquisition in CI.
2. Specify the TYPESAFE secret binding and fork-PR credential policy.
3. Decide blocking versus report-only behavior for the live semantic judgment.
4. Specify who owns/installs the local pre-commit hook.

`pre-commit-config.yaml.example` and `workflow.yaml.example` are inactive
examples. They call the same runner. The workflow intentionally lacks tool
setup and secret binding until those decisions arrive. Do not copy it into
`.github/workflows` or install the hook yet.

`tests/test_diagram_gate.py` uses controlled result envelopes to prove that a
negative edge judgment fails automation even when the judge command succeeds,
and that missing/not-judged/error responses cannot pass. These tests verify
gate plumbing, not live-model drift detection. The real dry-run verifies the
shipped diagram subset. A live positive baseline and controlled code-drift
negative judgment remain required before claiming acceptance; no semantic
pass or code-drift detection is claimed by this draft.
