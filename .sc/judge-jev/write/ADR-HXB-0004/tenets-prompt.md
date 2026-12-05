# List what ADR-HXB-0004 requires

`ADR-HXB-0004` (ADR): Dev/fix task.close decision diagram

List every separate thing this record requires, one tenet each. Do not write, improve or review the record. Another writer will write a new record from your list alone and will never see the text below, so anything you leave out is lost and anything you add becomes a requirement.

## The record

### Context

### Decision

<!-- GENERATED MERMAID FROM plugins/hexide-bd/diagrams/dev-fix-close.yaml -->

### Rationale

### Consequences

## PRD clauses that govern it

- **hxd-ajm.8.5-description** arch-ab 14:50 PT, Rand 14:35/14:36 (abd-1ua.43-.46 mirrored for hexide-bd). Each hexide hook and the cron gets one ADR (raptor template, ADR-HXB-00xx) whose decision is its Mermaid diagram. Source: the existing SSOT plugins/hexide-bd/diagrams/<name>.yaml -> rendered .md (copy the Mermaid, nothing invented). The yaml stays the single source; the ADR embeds the generated Mermaid and render.sh regenerates it (no duplicate hand-kept copy).
- **hxd-ajm.8.5-acceptance** 1) Three ADRs pass judge-jev. 2) Each ADR's Mermaid is byte-equal to render.sh output from its yaml (a CI check). 3) A closed QA bead.
- **hex-lead-post-50** no hook may refuse a close, so the diagram ADRs (.8.5) must show the hooks after hxd-ajm.50 (hexad converts refusals to warnings and removes the LAND hold). Base the ADRs on the post-.50 diagrams

## Rules

1. One tenet is one obligation: one thing a single test, command or file inspection could show to be true or false. A statement with a list gives one tenet per item. "A and B" gives two. A condition with its obligation ("when X, the server does Y") is one tenet; keep the condition in it.
2. Keep every obligation the record imposes. Do not add, drop, narrow, widen or strengthen one.
3. A reason or purpose is not a tenet. Put it under `rationale`.
4. Write each tenet in plain words and name every thing in full: no "it", "that type", "the above", "as follows".
5. Keep every name, number, path, command and code identifier exactly as the record has it, in backticks.
6. For each tenet give the PRD clauses it serves (`prd`), or an empty list. A tenet that contradicts a clause stays in `tenets` and is also listed under `conflicts`.
7. Under `terms`, list every project term a tenet uses with its meaning, taken from the record or the repository (`source`: the file and line). No meaning found: `"meaning": null`.
8. Under `must_not_say`, list what the clauses above forbid a record from saying, where this record could be tempted to say it.

For an ADR, give each tenet a `part` in place of a modal: `decision` (what was decided), `problem` (the problem that forced a decision), `force` (a constraint that shaped it), `alternative` (an option considered, with why it was rejected), `benefit` or `cost` (a consequence).

## Return

One JSON object and nothing else:

    {"record_id": "ADR-HXB-0004",
     "tenets": [{"id": "T1", "part": "decision", "text": "<one obligation in plain words>", "from": "<statement number or section>", "prd": ["<clause id>"]}],
     "rationale": ["<a reason the record gives>"],
     "terms": [{"name": "<term>", "meaning": "<meaning or null>", "source": "<file:line>"}],
     "must_not_say": ["<what a clause forbids>"],
     "conflicts": [{"tenet": "T1", "clause": "<clause id>", "why": "<how they disagree>"}]}
