# Plan checks

A sufficient plan makes the script exit 0. Otherwise print one line per problem:

`<file or bead>: <what is wrong>. Fix: <what to write>`

All checks are decidable from files and beads without model calls. Reviewers retain judgement; their findings are beads in the same form.

Implementation status/manual fallback: `../../../references/scripts-needed.md`.

| # | Check | Example line |
|---|---|---|
| C1 | Generated phase file parses through atm-bd’s `load_phase_config`; its `[plugin]` profile imports | `.atm-bd/phase-o.toml: PHASE_CONFIG_INVALID. Fix: correct profile template inputs and regenerate the phase file` |
| C2 | Phase epic exists with the title pattern | |
| C3 | Intent file exists and is nonempty; anchors file parses; each anchor contains the user's verbatim words; each locked anchor has a recorded passing screen | `anchors.json ANC-004: no provenance text. Fix: paste the user's words that state it` |
| C4 | Each layer-record module has a boundary file and a record folder containing records; boundary lint passes | `docs/<module>/: no records. Fix: write the module's requirements with the record template` |
| C5 | Records parse, have unique ids, and reside in layer-record modules or cross-module folders | |
| C6 | Record-overlap report has zero duplicates and conflicts | `REQ-0601 / REQ-0803: conflict reported. Fix: resolve in one record and delete the competing statement` |
| C7 | Wave beads use `bd mol pour` with `.beads/formulas/`, `branch`, `worktree` and, once started, `base_commit`. Phase has waves, post-mortem blocked by findings, and planner-poured `stage:land` child assigned lead, blocked by phase review at pour and FINAL once labelled | `<wave>: missing formula or branch/worktree; pour with both`. `<land>: missing review blocker; bd dep add <land> <review>` |
| C8 | Dev/review/finding beads are wave children, except parallel-work children under their coordinator; each dev/fix bead's label or assignee identifies its module, which contains its paths; apply `../../../references/parallel-work.md` rule 9 to same-crate dependencies | `<bead>: missing wave parent. Fix: parent it under its wave` |
| C9 | Each initial-deliverable planning bead states delivered types, traits or signatures as code | `<bead>: no types, traits or signatures. Fix: add the declarations this bead delivers, as code` |
| C10 | Cited record/anchor ids exist; every work bead cites at least one of each | `<bead>: cites REQ-0999, which does not exist` |
| C11 | Each module record is cited by a bead in that module | `REQ-0503: cited by no bead. Fix: add it to the delivering bead or a new bead` |
| C12 | Naming another module's item requires an edge to a bead in that module | `<bead>: uses <other module>::<Item>, no edge. Fix: add the blocks edge` |
| C13 | Graph is acyclic; `bd ready` returns at least one bead | |
| C14 | Wave 1 has Hexide and quality-mgr review beads blocked by its dev beads; every fix/finding pair has a non-blocking `related` link, including FINAL-wave fixes parented under their finding | |
| C15 | Every dev/fix/QA bead has exactly one matching `stage:dev`/`stage:fix`/`stage:qa` label, `metadata.phase = <x>`, and an existing `.atm-bd/phase-<x>.toml`; subtask children use only `stage:subtask` and are not dev beads | `<bead>: missing stage:dev label or metadata.phase. Fix: set both at plan or pour` |
| C16 | Mechanically check `../../../references/parallel-work.md` rule 9 for each parallel-work parent: brief has `## Coordination`; each child has `stage:subtask`, no assignee and no `hexide-lite` label; merge/validate child is blocked by every work child and named in `## Coordination` | `<bead>: missing coordination heading or blocked merge child. Fix: add the parent brief and final child as in parallel-work.md rule 9` |

Never edit the script, plan or graph to make it pass. Exit 0 only with zero problem lines. Print results to stdout, errors to stderr; never silence stderr.

Check record/work beads for briefs; record briefs require covering every source obligation. Dev briefs follow `../../../references/dev-bead.md`, not signatures of already-written code.
