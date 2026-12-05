# Write ADR-HXB-0005: Phase cron decision diagram

Write 3 complete candidate texts for the ADR record `ADR-HXB-0005`. Each candidate stands alone. Each must require every tenet below and nothing else.

## Tenets: what the record must require

- **T1** [decision] `ADR-HXB-0005` is the one ADR dedicated to the `phase cron`. (hxd-ajm.8.5-description)
- **T2** [force] `ADR-HXB-0005` uses the `raptor template`. (hxd-ajm.8.5-description)
- **T3** [decision] The Decision in `ADR-HXB-0005` is the embedded `Mermaid` diagram generated from `plugins/hexide-bd/diagrams/phase-cron.yaml`. (hxd-ajm.8.5-description)
- **T4** [decision] `plugins/hexide-bd/diagrams/phase-cron.yaml` is the sole source for the `phase cron` diagram. (hxd-ajm.8.5-description)
- **T5** [force] The source diagram for `ADR-HXB-0005` must reflect the state after `hxd-ajm.50`. (hex-lead-post-50)
- **T6** [decision] `render.sh` regenerates the `Mermaid` in `ADR-HXB-0005` from `plugins/hexide-bd/diagrams/phase-cron.yaml`. (hxd-ajm.8.5-description)
- **T7** [force] `CI` checks that the embedded `Mermaid` in `ADR-HXB-0005` is byte-equal to the `Mermaid` that `render.sh` renders from `plugins/hexide-bd/diagrams/phase-cron.yaml`. (hxd-ajm.8.5-acceptance)

## PRD clauses it must agree with

- **hxd-ajm.8.5-description** arch-ab 14:50 PT, Rand 14:35/14:36 (abd-1ua.43-.46 mirrored for hexide-bd). Each hexide hook and the cron gets one ADR (raptor template, ADR-HXB-00xx) whose decision is its Mermaid diagram. Source: the existing SSOT plugins/hexide-bd/diagrams/<name>.yaml -> rendered .md (copy the Mermaid, nothing invented). The yaml stays the single source; the ADR embeds the generated Mermaid and render.sh regenerates it (no duplicate hand-kept copy).
- **hxd-ajm.8.5-acceptance** 1) Three ADRs pass judge-jev. 2) Each ADR's Mermaid is byte-equal to render.sh output from its yaml (a CI check). 3) A closed QA bead.
- **hex-lead-post-50** no hook may refuse a close, so the diagram ADRs (.8.5) must show the hooks after hxd-ajm.50 (hexad converts refusals to warnings and removes the LAND hold). Base the ADRs on the post-.50 diagrams

The record must not say:

- The embedded `Mermaid` can be edited independently of `plugins/hexide-bd/diagrams/phase-cron.yaml`.
- `ADR-HXB-0005` can invent a `phase cron` transition or alter the generated `Mermaid`.
- A diagram from before `hxd-ajm.50` governs `ADR-HXB-0005`.
- A hook can refuse a close or impose the removed `LAND` hold.

## Terms

Each term below reaches the judge as a definition, with this meaning. Use each one spelled exactly as listed, and do not define it again in the record. Do not use a term whose meaning is `null`; say the thing in plain words.

- `ADR-HXB-0005`: The architecture decision record for the phase cron decision diagram.
- `phase cron`: The hexide-bd cron whose diagram describes one tick.
- `raptor template`: The standalone Markdown template for an architecture decision record.
- `plugins/hexide-bd/diagrams/phase-cron.yaml`: The phase cron diagram's single source of truth.
- `render.sh`: The script that renders each diagram from its YAML source.
- `Mermaid`: The diagram text generated from the YAML and embedded in the architecture decision record.
- `hxd-ajm.50`: The work that converts hook close refusals to warnings and removes the LAND hold.
- `CI`: The automated check of the embedded diagram's byte equality with the rendered output.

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

    {"record_id": "ADR-HXB-0005",
     "candidates": [{"n": 1, "varies": "<what differs>", "text": "<the complete text, from the first section heading>", "covers": {"T1": [1], "T2": [2]}}],
     "cannot": [{"tenet": "T3", "why": "<what stops it being stated so that it can be checked>"}]}

`covers` maps every tenet id to the names of the sections that state it, in place of numbers. Do not call the judge. Do not edit files. Do not ask how to word something. A tenet that cannot be written to pass goes under `cannot`, and the candidates are written without it.
