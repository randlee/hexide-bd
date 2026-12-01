# Records: looking up any REQ, NFR or ADR id

hexide-bd keeps one Raptor database holding the records of both repositories: atm-bd's (REQ-ABT, REQ-ABL, ...) and hexide-bd's own (REQ-HXB, NFR-HXB, ...). Every agent that cites or reads a record id, from either repository, looks it up here. No agent reads another repository's record Markdown directly.

The database is generated and not committed (`.sc/raptor/records.db` is ignored). Rebuild it whenever a record changes in either repository, and write the atm-bd revision you imported next to the judge evidence.

```bash
R=<raptor checkout, branch integration/judge-jev, with .venv>
P=$R/.venv/bin/python
A=<atm-bd checkout: develop, or the branch whose records you cite>
D=.sc/raptor/records.db
$P $R/scripts/extract.py --project-root "$A" --output <tmp>/atm-bd.json       # must print "issues": 0
$P $R/scripts/extract.py --project-root .    --output <tmp>/hexide-bd.json    # must print "issues": 0
$P $R/scripts/load_sqlite.py <tmp>/atm-bd.json    "$D"
$P $R/scripts/load_sqlite.py <tmp>/hexide-bd.json "$D"
$P $R/scripts/raptor_query.py list --db "$D"
$P $R/scripts/raptor_query.py get REQ-ABT-0010 REQ-HXB-0001 --db "$D"
```

Look up a record: `$P $R/scripts/raptor_query.py get <id> --db .sc/raptor/records.db`.

REQ-ABL records are on atm-bd PR #13 until it merges; to cite an ABL id, import from a checkout of that branch (or a later one built on it) and say which revision.
