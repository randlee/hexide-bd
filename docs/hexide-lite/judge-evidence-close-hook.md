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
| REQ-HXB-0002 | **term below gate, judge-jev#170** | 0.56 (0.56, 0.56, 0.58) | 9-r1..r3 |
| REQ-HXB-0004 | **term below gate, judge-jev#170** | 0.30, then 0.12 | 11-r1, 12-r1 |
| REQ-HXB-0005 | **term below gate, judge-jev#170** | 0.56 / 0.50 (2 statements, split per arch-ai); obligations 1 | 1-r1..r3 (round after split) |

jj-lead (judge-jev owner) found the cause of the term results for REQ-HXB-0002 and 0004 (randlee/judge-jev#170). With 0.10.0, the term question returns P(yes) near 0.63 for any statement that uses project terms. The supplied definitions do not change that, and a plain control statement scores 0.91. These two are not defects in the records: no further rewording until #170 is decided. REQ-HXB-0005 was split into two statements per arch-ai: obligations now 1 each, term below gate with diagnosis none, same issue. All three are with arch-ai and with jj-lead (judge-jev) as judge questions. Diagnosis named no part of the statement for any of them. Per the H14b rule, they must pass before this PR merges.
