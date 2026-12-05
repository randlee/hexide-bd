# Write ADR-HXB-0003: task.start hook decision diagram

Write 3 complete candidate texts for the ADR record `ADR-HXB-0003`. Each candidate stands alone. Each must require every tenet below and nothing else.

## Tenets: what the record must require

- **T1** [decision] `ADR-HXB-0003` is the dedicated `raptor`-template ADR for the `task.start` hook. (hxd-ajm.8.5-description)
- **T2** [decision] The Decision in `ADR-HXB-0003` embeds the generated `Mermaid` diagram for `task.start`. (hxd-ajm.8.5-description)
- **T3** [decision] `plugins/hexide-bd/diagrams/task-start.yaml` is the single source of the `task.start` decision diagram. (hxd-ajm.8.5-description)
- **T4** [force] The `task.start` diagram in `ADR-HXB-0003` must come from the version of `plugins/hexide-bd/diagrams/task-start.yaml` after `hxd-ajm.50`. (hex-lead-post-50)
- **T5** [decision] `render.sh` regenerates the embedded `Mermaid` for `ADR-HXB-0003` from `plugins/hexide-bd/diagrams/task-start.yaml`. (hxd-ajm.8.5-description)
- **T6** [force] CI checks that the `Mermaid` in `ADR-HXB-0003` equals the `Mermaid` in `plugins/hexide-bd/diagrams/task-start.md` byte for byte. (hxd-ajm.8.5-acceptance, hxd-ajm.8.5-description)

## PRD clauses it must agree with

- **hxd-ajm.8.5-description** arch-ab 14:50 PT, Rand 14:35/14:36 (abd-1ua.43-.46 mirrored for hexide-bd). Each hexide hook and the cron gets one ADR (raptor template, ADR-HXB-00xx) whose decision is its Mermaid diagram. Source: the existing SSOT plugins/hexide-bd/diagrams/<name>.yaml -> rendered .md (copy the Mermaid, nothing invented). The yaml stays the single source; the ADR embeds the generated Mermaid and render.sh regenerates it (no duplicate hand-kept copy).
- **hxd-ajm.8.5-acceptance** 1) Three ADRs pass judge-jev. 2) Each ADR's Mermaid is byte-equal to render.sh output from its yaml (a CI check). 3) A closed QA bead.
- **hex-lead-post-50** no hook may refuse a close, so the diagram ADRs (.8.5) must show the hooks after hxd-ajm.50 (hexad converts refusals to warnings and removes the LAND hold). Base the ADRs on the post-.50 diagrams

The record must not say:

- The embedded `Mermaid` is a separately maintained source or can be edited by hand.
- A prose description or a modified diagram can replace the exact generated `Mermaid`.
- The source is a pre-`hxd-ajm.50` diagram.
- A hook may refuse a close or impose the former `LAND` hold.
- `hxd-ajm.50` requires changing a `task.start` transition beyond what the post-`hxd-ajm.50` YAML shows.

## Terms

Each term below reaches the judge as a definition, with this meaning. Use each one spelled exactly as listed, and do not define it again in the record. Do not use a term whose meaning is `null`; say the thing in plain words.

- `ADR-HXB-0003`: The architecture decision record for the task.start hook decision diagram.
- `task.start`: The hexide-bd task start hook.
- `raptor`: The repository's record template format used for the hook ADR.
- `Mermaid`: The fenced flowchart in the rendered task.start Markdown.
- `plugins/hexide-bd/diagrams/task-start.yaml`: The authoritative diagram data for task.start.
- `render.sh`: The diagram renderer that generates Markdown from the diagram YAML.
- `plugins/hexide-bd/diagrams/task-start.md`: The generated Markdown diagram for task.start.
- `hxd-ajm.50`: The change that converts close refusals to warnings and removes the LAND hold.
- `CI`: The continuous integration check for byte equality between embedded and generated Mermaid.

## How it is judged

A judge reads this record and the definitions of the terms listed above, and nothing else: any other definition does not count. It answers the questions below with a choice and a confidence. The record passes when every answer is a passing choice at confidence 0.6 or higher.

| Question | Passing choice | Failing choices |
| --- | --- | --- |
| `context`: does its context name the problem and the forces behind the decision? | `problem and forces` | `background only`, `missing` |
| `alternatives`: does it name the alternatives considered? | `named with reasons rejected` | `named only`, `none` |
| `consequences`: does it name the decision's consequences? | `positive and negative` | `positive only`, `missing` |

So: Context states the problem and each force; every alternative says why it was rejected; Consequences names at least one cost.

## Format

Write only the sections named here, each under its `###` heading, in this order. Do not write the record's title line, its Status, Version, Created, Last Updated or Owner lines, or any other section.

- `### Context`: the problem and each force.
- `### Decision`: what was decided.
- `### Rationale`: why.
- `### Consequences`: a `**Positive:**` list and a `**Negative:**` list, one bullet each.
- `### Alternatives Considered`: for each alternative, `#### Alternative <number>: <name>`, then `**Description:**` and `**Why Rejected:**`, each followed by its text on the next line.

## Make the 3 candidates differ

Each candidate differs from the others in at least one of these. Say which in `varies`.

- **check**: what would show a statement true: a unit test, a command's output, or the content of a named file.
- **grain**: one statement per tenet as listed, or one defined term that names several parts with one statement requiring each part.
- **terms**: the listed terms used as listed, or spelled out in plain words in each statement.

## Return

One JSON object and nothing else:

    {"record_id": "ADR-HXB-0003",
     "candidates": [{"n": 1, "varies": "<what differs>", "text": "<the complete text, from the first section heading>", "covers": {"T1": [1], "T2": [2]}}],
     "cannot": [{"tenet": "T3", "why": "<what stops it being stated so that it can be checked>"}]}

`covers` maps every tenet id to the names of the sections that state it, in place of numbers. Do not call the judge. Do not edit files. Do not ask how to word something. A tenet that cannot be written to pass goes under `cannot`, and the candidates are written without it.
