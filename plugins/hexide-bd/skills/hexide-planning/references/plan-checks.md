# Plan checks

"Enough of a plan" is a script that exits 0. Until it does, it prints one line per problem:

`<file or bead>: <what is wrong>. Fix: <what to write>`

Every check is decidable from files and beads, with no model call. Judgement stays with the reviewers, whose findings are beads in the same form.

**Status: specified, not written.** The graph checks exist in the `atm-beads` skill (`validate-plan`: one line per problem, exit 0 when valid). The content checks below are a proposal and have not been run.

| # | Check | Example line |
|---|---|---|
| C1 | The generated phase file parses through atm-bd’s `load_phase_config`, and its `[plugin]` profile imports | `.atm-bd/phase-o.toml: PHASE_CONFIG_INVALID. Fix: correct the profile template inputs and regenerate the phase file` |
| C2 | The phase epic exists with the title pattern | |
| C3 | The intent file exists and is not empty; the anchors file parses; every anchor has the user's verbatim words; every locked anchor has a passing screen on file | `anchors.json ANC-004: no provenance text. Fix: paste the user's words that state it` |
| C4 | Every module in the layer record has a boundary file and a record folder with at least one record; the boundary lint passes | `docs/<module>/: no records. Fix: write the module's requirements with the record template` |
| C5 | Every record parses; ids are unique; every record sits under a module the layer record names, or under the cross-module folders | |
| C6 | The record-overlap report lists zero duplicates and zero conflicts | `REQ-0601 / REQ-0803: conflict reported. Fix: resolve in one record and delete the other statement` |
| C7 | The phase contains its wave beads and a phase-end post-mortem; every finding blocks the post-mortem | `<phase>: missing post-mortem. Fix: create it as a phase child` |
| C8 | Each dev, review and finding bead is a child of its wave, except parallel-work children under their coordinating parent; each dev/fix bead’s module is identifiable by label or assignee and its paths are inside that module; apply wave-flow rule 9 for same-crate dependencies | `<bead>: missing wave parent. Fix: parent it under its wave` |
| C9 | Every planning bead for an initial deliverable states its types, traits or signatures as code | `<bead>: no types, traits or signatures. Fix: add the declarations this bead delivers, as code` |
| C10 | Every record id and anchor id a bead cites exists; every work bead cites at least one of each | `<bead>: cites REQ-0999, which does not exist` |
| C11 | Every record of a module is cited by at least one bead of that module | `REQ-0503: cited by no bead. Fix: add it to the bead that delivers it, or a new bead` |
| C12 | A bead whose text names an item from another module has an edge to a bead of that module | `<bead>: uses <other module>::<Item>, no edge. Fix: add the blocks edge` |
| C13 | The graph has no cycle and `bd ready` returns at least one bead | |
| C14 | Wave 1 has Hexide and quality-mgr review beads blocked by its dev beads; each fix and finding have a non-blocking `related` link, including FINAL-wave fixes that are children of their finding | |
| C15 | Every dev, fix and QA bead has exactly one `stage:dev`, `stage:fix` or `stage:qa` label matching its work (subtask children use `stage:subtask` only and are not dev beads), `metadata.phase = <x>`, and an existing `.atm-bd/phase-<x>.toml` | `<bead>: missing stage:dev label or metadata.phase. Fix: set both at plan or pour` |
| C16 | For every parallel-work parent, check wave-flow rule 9 mechanically: the brief has `## Coordination`, every child is `stage:subtask` with no assignee or `hexide-lite` label, and the merge/validate child is blocked by every work child and named in `## Coordination` | `<bead>: missing coordination heading or blocked merge child. Fix: add the parent brief and final child as in wave-flow rule 9` |

Rules for the script: never edit it, the plan or the graph to make it pass; exit 0 only on zero lines; print to stdout, errors to stderr, and never silence stderr.

A swarm dev bead is checked differently from a planning bead: it must hold the parts of the brief (`../../hexide-swarm/references/dev-bead.md`), not signatures of code that is already written.
