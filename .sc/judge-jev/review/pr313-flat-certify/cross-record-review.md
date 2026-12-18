# Cross-record review: flat certification fields

Fresh pinned-Raptor import: 24 records, zero diagnostics. Both changed candidates were compared with all 23 other records using --against-all --split (45 model pairs per candidate, zero skips), and the fresh imported requirement statements and ADR decisions were read. The shared close input representation changes under arch-hex ruling 01MA3KFBQFWADNRZ552E983PNY; existing edges/outcomes remain.

| Candidates | Compared record | Finding | Resolution/evidence |
|---|---|---|---|
| ADR-HXB-0004 and 0006 | REQ-HXB-0001 | none | Assignment ownership and same-file scheduling are unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0007 | none | The existing close implementation is retained; the real ATM renderer matrix proves why the input representation changes. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0008 | none | Lite/swarm install combinations are unchanged; the real lite installation is exercised. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0009 | none | Base formula/template locations and copy cardinality are unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0010 | none | Shared-base upgrade coordination is unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0011 | none | Installation conflict detection is unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0012 | none | Role/formula ownership paths are unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0013 | none | Provider settings and phase loading locations are unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0014 | none | Profile-base declarations are unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0015 | none | Role instruction content and harness equality are unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0016 | none | Package defaults and repository override paths are unchanged. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0017 | none | Profile folders and shared base are unchanged. |
| ADR-HXB-0004 and 0006 | NFR-HXB-0001 | none | The task-close entrypoints remain below 100 lines; the shared helper adds two lines. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0002 | none | Existing bead-not-closed gate and approved self-certification branch are unchanged; model overlap is compatible (0.98). |
| ADR-HXB-0004 and 0006 | REQ-HXB-0003 | none | Inbox checking remains on both normal and certified paths; model overlap is compatible (0.98/0.99). |
| ADR-HXB-0004 and 0006 | REQ-HXB-0005 | none | The only successful close actions remain task.close and cron.trigger; no agent lifecycle command is added. |
| ADR-HXB-0004 and 0006 | REQ-HXB-0006 | none | Case-study collector paths and wave sources are unchanged. |
| ADR-HXB-0004 and 0006 | ADR-HXB-0003 | none | task.start remains passive and its request/phase/ownership gates are unchanged. |
| ADR-HXB-0004 and 0006 | ADR-HXB-0005 | none | Cron assignment/parent-closing decisions are unchanged. |
| ADR-HXB-0004 and 0006 | ADR-HXB-0007 | none | task.assign ownership and request gates are unchanged. |
| ADR-HXB-0004 and 0006 | ADR-HXB-0001 | none | Wave freeze/convergence, review ownership and phase reporting are unchanged. |
| ADR-HXB-0004 and 0006 | ADR-HXB-0002 | none | The narrow class(a) +2-line change is explicitly approved by arch-hex; hot-path triage remains unchanged. |
| ADR-HXB-0004 | ADR-HXB-0006 (both directions) | no conflict or duplicate | Shared flat-field validation is intentionally common; dev commit evidence and QA findings checks remain distinct. All existing close diagram edges pass. |

No unresolved conflict, overlap or gap. The two high-overlap pairs per candidate refine the same existing bead/inbox requirements; the model marks them compatible, and neither existing obligation changes.
