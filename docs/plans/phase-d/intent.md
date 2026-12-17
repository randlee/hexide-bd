# phase-d intent

Rand, 16 Dec 2026, verbatim. Locked by Rand 18:20 16 Dec ("Lock them.") as ANC-147 to ANC-153, in order; carried: ANC-003, ANC-004, ANC-005 (phase c), ANC-014, ANC-142, ANC-145 (.sc/plan-anchor/h1).

1. "Out goal today is to get a simple set of cron/hooks nailed down and NOT touched so that we can work on value adds like beads-cache and continuity so bd and ci logic can be consolidated and 'things just work' with very little agent detailed sets to calls necessary"
2. "I don't want changes I am locking down in one hook to impact another hook. If details, such as how names are compared ... name comparison MUST be consistent in assign/close/open" / "same_agent should be used to verify in all situations"
3. "task assign would verify that bd and task agree."
4. "if we block non-typed request, that would disallow any NON phase task" / "untyped is non-applicabl[e]"
5. "self-certify should require some acknowledment from the agent that what it is certifying was actually completed."
6. "there is only one worktree per wave and phase-lead should be responsible for creating wave worktree and stacking properly."
7. "comments or tests are exempt from line count." / "Make sure you added 10% margin for all additions."

Deliverable: the hook set defined 16 Dec (task.start, task.assign, task.close dev/fix + QA, hook-strategy.md) merged and locked; cron defined and locked; every hook/cron document consistent with no contradictions; carried phase-c work landed; atm-bd workarounds removed as atm-bd phase d lands.

Phase lead: hex-lead; architect: arch-hex (Rand 17 Dec). Nothing else is in scope.

Hook router (Rand 17 Dec): open edge cases E1 (template phase differs from the bead id's phase) and E2 (the untyped-call refusal rule, to study for false blocks) are studied in a later phase (Rand 17 Dec); they are not beads.

Decisions 17 Dec (Rand: "make any calls on final decisions so both phases on both repos complete without any additional input from me"): hook adapters ship in phase e (hxd-phase-d.3); the hook/cron reference list moves into the repo (hxd-phase-d.1); hook_tests_delete is declined, the hook tests stay as the spec.
