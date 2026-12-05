These pointers bind the three diagram ADRs to named Python functions. The
TOML format follows atm-bd `docs/abd-1ua-43-44-hook-diagrams` at `4c7594f`.
`verified_record_hash` is Raptor's normalized record-section hash, obtained
through `scripts.pointers.record_section` and `record_hash` from the
hot-path-touch Raptor checkout; it is not the whole-file Jev acceptance hash.

ADR-HXB-0003 covers start applicability and warning handling (`handle`, `run`).
ADR-HXB-0004 covers development evidence, close handling, and warning handling
(`verify_dev_evidence`, `handle`, `run`). ADR-HXB-0005 covers the cron decision,
build, dispatch, refresh, and tick functions. Its `template_map` and `action`
pointers cover template selection and submission to ATM.

The hooks render no templates. The cron selects these files under
`plugins/hexide-bd/references/` and submits their bytes to ATM:

- `dev-assignment.xml.j2` (dev and fix)
- `qa-assignment.xml.j2`
- `review-assignment.xml.j2`
- `land-assignment.xml.j2`
- `architect-triage-assignment.xml.j2`
- `quality-wave-review-assignment.xml.j2`

These XML/Jinja files are documented here rather than mislabeled as Python
symbol pointers. Raptor's current implementation query languages are Python
and Rust. Direct template symbol pointers need upstream language support.

Validation with the hot-path-touch Raptor build:

```sh
python /path/to/raptor/scripts/repo_import.py --project-root . --db /tmp/hexide-pointers.db --index /tmp/hexide-pointers.json
raptor implements validate --db /tmp/hexide-pointers.db --repo-root .
raptor implements matches --db /tmp/hexide-pointers.db --repo-root . --commit HEAD
raptor implements freshness --records-root . --db /tmp/hexide-pointers.db
```

Use Raptor's Python environment for the import command. The database and
matches are generated evidence; do not author implementation_matches by hand.
Re-import after changes to records, pointer files, or HEAD before checking
freshness. Symbol resolution is structural validation, not a semantic Jev
judgment of code against the diagram.
