# Hexide hook strategy

Rules every hexide-bd task hook follows. Shared tests: `plugins/hexide-bd/tests/test_hook_strategy.py`. task.start and task.assign run every case. task.close (dev/fix and QA) runs the gates, the name table (the caller is the checked party), the inbox and read cases and the self-certify cases.

1. **Gate order.** Phase running hexide-bd → typed bead request → on task.close, a non-empty `certify` skips the bead read and is checked with the close's own evidence (rule 7) → the bead read (rule 4) → this phase and a stage label → the hook's own decision. Another profile's phase, or an untyped request, is not-applicable; on task.close a malformed request on a hexide phase is refused REQUEST_INVALID (Rand, 17 Dec 00:32: invalid model returns a validation error). *Source: Rand, 16 Dec: non-phase tasks must not be blocked; atm-bd-lite phases are passive.*
2. **Name rule.** One function, `atm_bd_types.same_agent`. A bd assignee is `name` or `name@team`, and a bare name means the hook's team. Name and team must both match. Cross-team assignment is legitimate. *Source: Rand, 16 Dec.*

   | bd assignee | party (hook team sc-compose) | match |
   |---|---|---|
   | comp | comp@sc-compose | yes |
   | comp@sc-compose | comp@sc-compose | yes |
   | comp@hermes | comp@hermes | yes |
   | comp | comp@hermes | no |
   | comp@sc-compose | comp@hermes | no |
   | comp@hermes | comp@sc-compose | no |
   | comp | other@sc-compose | no |
   | (unassigned) | comp@sc-compose | no |

3. **Refuse, never warn.** A refusal is returned to the caller. There are no stderr-only warnings. Exception to rule 1: when the launcher finds no usable interpreter it cannot read the phase profile, so it refuses every task request, and doctor flags it. *Source: Rand, 16 Dec.*
4. **Minimal calls.** A hook call makes at most one `bd show`. It runs no git or other commands unless its diagram has them. *Source: Rand's 4 Dec task-start design (89146cc).*
5. **One router, profile decisions.** atm-bd owns routing, request validation, interpreter selection and the one bead read. Hexide supplies route rows, Pydantic variable models and one script per route family. Shared modules contain only shared script decisions; a change to one script must not change another hook's behaviour. *Source: Rand, 17 Dec, hook-router design sections 8a/8b.* The temporary [atm-bd#497](https://github.com/randlee/atm-bd/issues/497) adapter restores the old stage dispatch after the router's read; the selected script validates its own variables. Remove that adapter when stage-aware model selection ships. *Adapter approved by arch-hex, 18 Dec.*
6. **The diagram is the spec.** Each hook's `plugins/hexide-bd/diagrams/<hook>.yaml` is its spec, and the code matches it exactly. *Source: `.sc/hexide/context.md` item 2.*
7. Self-certify (Rand, 17 Dec 21:24): after `ATM_HOOK_TIMEOUT` and one failed retry, the agent closes again with the optional message variable `certify` set to exactly `I certify bead` followed by the task id and `is closed`, certifying that it closed the bead. The hook checks it against the request's task id, runs the close's own evidence check, and passes without calling bd.


## Related

- [.sc/hexide/context.md](../../../.sc/hexide/context.md) item 2 (hooks)
- [docs/architecture.md](../../../docs/architecture.md)
- [README.md: Compatibility with atm-bd](../../../README.md#compatibility-with-atm-bd)
- Diagrams: [task-start.yaml](task-start.yaml), [task-assign.yaml](task-assign.yaml), [dev-fix-close.yaml](dev-fix-close.yaml), [qa-close.yaml](qa-close.yaml), [cron.yaml](cron.yaml)
- ADRs: [ADR-HXB-0003](../../../docs/hexide-bd/adr/ADR-HXB-0003.md) (task.start), [ADR-HXB-0007](../../../docs/hexide-bd/adr/ADR-HXB-0007.md) (task.assign), [ADR-HXB-0004](../../../docs/hexide-bd/adr/ADR-HXB-0004.md) (dev/fix close), [ADR-HXB-0006](../../../docs/hexide-bd/adr/ADR-HXB-0006.md) (QA close), [ADR-HXB-0005](../../../docs/hexide-bd/adr/ADR-HXB-0005.md) (cron)
- Records: [REQ-HXB-0001](../../../docs/hexide-bd/requirements/REQ-HXB-0001.md) (assign names the pour assignee), [REQ-HXB-0002](../../../docs/hexide-lite/requirements/REQ-HXB-0002.md), [REQ-HXB-0003](../../../docs/hexide-lite/requirements/REQ-HXB-0003.md), [REQ-HXB-0005](../../../docs/hexide-lite/requirements/REQ-HXB-0005.md), [NFR-HXB-0001](../../../docs/hexide-lite/requirements/NFR-HXB-0001.md) (close hook)
