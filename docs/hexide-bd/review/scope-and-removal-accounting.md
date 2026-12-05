# Scope reviews and removal accounting

The wave-end formula accepts explicit `reduce` scopes: a crate (`core` or
`crates/core`) or an owner-listed module (`store:cache` becomes
`crates/store/cache`). A numeric suffix such as legacy `core:20` remains a
reduction target and selects the whole crate. No size threshold is inferred;
automatic module splitting awaits an authoritative source.

Each scope has an underscore-form review step ID and its own `scope` and
`reduce` arrays, pinned to `frozen_commit`. Scoping both arrays prevents the
launcher from expanding an explicit module review to the entire crate. Triage
needs every scope review and the quality review. Aggressive assignments request
the whole listed scope and actual `lines_reviewed_by_crate`, including disclosed
unreviewed paths. Both accepted reviewer agents and the original RUN prompt
remain byte-identical.

Triage creates one finding bead for every removal finding, including decisions
to keep code or mark a finding obsolete. `reviewer` plus `finding_ref` identifies
the source without duplicating an existing finding. A finding records its crate,
original `lines_saved` estimate and `lines_added_elsewhere`. Normal/conservative
`Finding.removes` supplies the estimate when the source has no `lines_saved`.

`removal_status` is landed, kept, obsolete or pending. Landed records measured
net `landed_lines`, a `sc_lint_delta` evidence reference, and a `commit`; kept
and obsolete record the owner's `reason`. Pending work remains open. These are
reporting dispositions, not new close, assignment or open guards.

Render `references/removal-accounting.md.j2` with `findings` containing the
actual phase-wide finding beads (including closed beads and earlier waves).
The estimated column sums original removal estimates; landed sums measured net
reductions. Kept, obsolete and pending sum the corresponding original estimates.
Do not replace a measured landed delta with its estimate. Every input row must
have its crate, estimate and disposition recorded; classify unresolved rows as
pending before rendering. The phase-end report carries this same table.

The requested prompt-rewrite-judge check is pending its authoritative source.
Hex-lead authorized edits without blocking on the missing tool
(ATM 01M948QNGYYZDP03TJHADAPZ3T). This is not a claim that the rewrite check ran.
