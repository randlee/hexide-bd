# Judge evidence: hexide-lite close-hook records

Judge: judge-jev 0.10.0, installed under `.claude/skills/judge-jev`. Threshold 0.6, gate questions checkable, obligations and term, with three runs when the first lands in the uncertain band.
Shared definitions: atm-bd `.sc/judge-jev/definitions.ttl` pinned at atm-bd develop b71c53b (PR #14 merged). Its content is byte-identical to PR #14 rev 8ab9d0580ee4b735ed924febce40c097397a5c5b, which the runs used. REQ-HXB-0001 and NFR-HXB-0001 were judged at 173efad, which carries the same attachments for those two records.
Index: hexide-bd only (`extract.py`, 0 issues). No diagnostics were filtered out.
Runs: `.sc/judge-jev/author/<record id>/`.

| Record | Result | Term median (runs) | Deciding runs |
|---|---|---|---|
| REQ-HXB-0001 | pass | 0.70 / 0.72 (2 statements) | 4-r1..r3 |
| REQ-HXB-0003 | pass | 0.60 (0.60, 0.60, 0.52) | 3-r1..r3 |
| NFR-HXB-0001 | pass | 0.66 (0.68, 0.58, 0.66) | 1-r1..r3 |
| REQ-HXB-0002 | pass (term fix) | 0.76 | termfix/termfix-1.json |
| REQ-HXB-0004 | **term below gate, judge-jev#170** (arch-ai: keep merged `closing agent`, no rewording) | 0.60 / 0.62 before merge; 0.50 / 0.56 after | termfix/termfix-1, -2, -3, -4 |
| REQ-HXB-0005 | pass (term fix) | 0.80 / 0.84 (2 statements) | termfix/termfix-1.json |

jj-lead (judge-jev owner) found the cause of the term results for REQ-HXB-0002 and 0004 (randlee/judge-jev#170). With 0.10.0, the term question returns P(yes) near 0.63 for any statement that uses project terms. The supplied definitions do not change that, and a plain control statement scores 0.91. These two are not defects in the records: no further rewording until #170 is decided. REQ-HXB-0005 was split into two statements per arch-ai: obligations now 1 each, term below gate with diagnosis none, same issue. All three are with arch-ai and with jj-lead (judge-jev) as judge questions. Diagnosis named no part of the statement for any of them. Per the H14b rule, they must pass before this PR merges.

## Term fix (2026-12-01)

Cause (jj-lead, judge-jev#170 / PR #171): Jev does not credit terms defined in a record's prose `Definitions:` paragraph, only definitions-file entries. Per arch-ai, every term REQ-HXB-0002, 0004 and 0005 defined for itself moved, in the record's own wording, into definitions entries attached to that record (`.sc/judge-jev/author/termfix/hxb.definitions.ttl`, to land in atm-bd `.sc/judge-jev/definitions.ttl` via ab-lead's PR #15). The two wordings of "hexide-lite" (0004, 0005) became one, 0005's, which quotes the owner. The 0002 what-to-fix sentence was dropped: the existing atm-bd term "fix of a refused answer" is already attached to 0002. The prose paragraphs were removed.
Re-judged once each (judge-jev 0.10.0, threshold 0.6, atm-bd definitions at b71c53b plus the new entries, run `hxb-termfix-1`): all three pass. REQ-HXB-0004's term is exactly at the gate (0.60).
Re-judged against atm-bd PR #15 head 457da07b8c6041d0db2a8c228f5b0e82dcf6b231 (the entries as landed; `closing agent` is `d:closing-agent-hxb` there), run `hxb-termfix-457da07`, `termfix/termfix-2-atm-bd-457da07.json`: REQ-HXB-0002 term 0.82, REQ-HXB-0004 0.62, REQ-HXB-0005 0.82 / 0.84. All pass. Pin: atm-bd 457da07 until #15 merges, then its develop merge.
arch-ai ruling (one "closing agent", REQ-ABT-0020's wording "the agent that requested the task close", attached to REQ-ABT-0020 and REQ-HXB-0004; `d:closing-agent-hxb` deleted): REQ-HXB-0004 re-judged once on #15 457da07 with that edit, run `hxb-0004-closing-agent-ruling`, `termfix/termfix-3-closing-agent-ruling.json`: verdict yes, but term 0.50, under the 0.6 confidence gate. Reported to arch-ai; wording unchanged pending their answer.
Repinned to atm-bd #15 head 024eb591b3d8244563b84e07a54dc84f9543f470 (ruling applied; definitions file identical to the local edit above). REQ-HXB-0004 re-judged once, run `hxb-0004-atm-bd-024eb59`, `termfix/termfix-4-atm-bd-024eb59.json`: verdict yes, term 0.56, under the 0.6 gate. With arch-ai; wording unchanged.
arch-ai ruling: REQ-HXB-0004 stays "term below gate, judge-jev#170"; merged definition kept, no rewording, no extra runs. Runs sent to jj-lead as evidence for the optional gate change.
atm-bd #15 merged to develop as 8bd475f; its definitions.ttl is byte-identical to 024eb59, so the runs above stand. Pin: atm-bd develop 8bd475f.

## Error ids (arch-ai ruling 11:50 PT 1 Dec, judge-jev 0.11.1)
REQ-HXB-0002 now refuses with `BEAD_NOT_CLOSED` (atm-bd REQ-ABT-0019): pass, term median 0.62 (0.62, 0.52, 0.68), runs REQ-HXB-0002/1-r1..r3, atm-bd develop 8eba074 definitions.
REQ-HXB-0003 now refuses with `INBOX_NOT_CLEAR` (atm-bd REQ-ABT-0020); prose Definitions removed (terms renamed to atm-bd's existing "unread message", "pending ack"): pass, term median 0.68 (0.70, 0.68, 0.62), runs REQ-HXB-0003/1-r1..r3, judged with five attachments not yet on atm-bd (REQ-HXB-0003/atm-bd-definitions.patch). Counts only once those land.
Re-judged against atm-bd PR #19 head 6a0194b6edfb3d636f83f6f11e8ee2c755294711 (attachments landed), judge-jev 0.11.1, runs hxb-0002-0003-6a0194b-r1..r3 (`termfix/atm-bd-6a0194b/`): REQ-HXB-0002 term median 0.74 (0.68, 0.74, 0.74), REQ-HXB-0003 term median 0.72 (0.68, 0.74, 0.72). Both pass. Pin: atm-bd 6a0194b until #19 merges.
