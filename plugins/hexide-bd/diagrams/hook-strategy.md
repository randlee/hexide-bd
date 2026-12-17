# Hexide hook strategy

Rules every hexide-bd task hook follows. Shared tests: `plugins/hexide-bd/tests/test_hook_strategy.py`. task.start and task.assign run every case. task.close (dev/fix and QA) runs the gates, the name table (the caller is the checked party), the inbox and read cases and the self-certify cases.

1. **Gate order.** Phase running hexide-bd → typed bead request → on task.close, a valid `self_certify` skips the bead read and is checked by vars (rule 7) → the bead read (rule 4) → this phase and a stage label → the hook's own decision. Failing either of the first two gates is not-applicable, never a refusal. *Source: Rand, 16 Dec: non-phase tasks must not be blocked; atm-bd-lite phases are passive.*
2. **Name rule.** One function, `hexide_names.same_agent`. A bd assignee is `name` or `name@team`, and a bare name means the hook's team. Name and team must both match. Cross-team assignment is legitimate. *Source: Rand, 16 Dec.*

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
5. **One file per hook.** The shared runner (`hexide_hook_io.py`) and common modules carry shared rules only; `owned()` in the runner is shared by task.start and task.assign, so a change there changes both. task.close is two hooks (dev/fix, QA), each with its own diagram and file, behind one ATM entry point (`task_close_hook_impl.py`) that routes by stage label. A change to one hook must not change another hook's behaviour. *Source: Rand, 16 Dec.*
6. **The diagram is the spec.** Each hook's `plugins/hexide-bd/diagrams/<hook>.yaml` is its spec, and the code matches it exactly. *Source: `.sc/hexide/context.md` item 2.*
7. **Hook timeout and self-certify.** ATM kills a task hook at 2.5 s and fails the command closed (`ATM_HOOK_TIMEOUT`). Direction (Rand, 16 Dec): the agent's response to `ATM_HOOK_TIMEOUT` belongs in the dev/fix and QA assignment templates as pre-determined steps. Self-certify: after `ATM_HOOK_TIMEOUT` and one failed retry, the agent fills an optional `self_certify` JSON in its close template vars (`bead`, `bd_state`, `commit`, `pr`, `reason`, `at`). The hook validates the form and passes without calling bd, and the phase-end report audits every self-certified task against bd and git. This depends on atm-bd exposing typed template vars ([atm-bd#450](https://github.com/randlee/atm-bd/issues/450)), planned for the next phase with Pydantic validation in verify (Rand, 16 Dec). Implemented for every task.close (`dev-fix-close.yaml`, `qa-close.yaml`; Rand, 16 Dec). Not implemented for task.start or task.assign.

## Related

- [.sc/hexide/context.md](../../../.sc/hexide/context.md) item 2 (hooks)
- [docs/architecture.md](../../../docs/architecture.md)
- [README.md: Compatibility with atm-bd](../../../README.md#compatibility-with-atm-bd)
- Diagrams: [task-start.yaml](task-start.yaml), [task-assign.yaml](task-assign.yaml), [dev-fix-close.yaml](dev-fix-close.yaml), [qa-close.yaml](qa-close.yaml), [cron.yaml](cron.yaml)
- ADRs: [ADR-HXB-0003](../../../docs/hexide-bd/adr/ADR-HXB-0003.md) (task.start), [ADR-HXB-0007](../../../docs/hexide-bd/adr/ADR-HXB-0007.md) (task.assign), [ADR-HXB-0004](../../../docs/hexide-bd/adr/ADR-HXB-0004.md) (dev/fix close), [ADR-HXB-0006](../../../docs/hexide-bd/adr/ADR-HXB-0006.md) (QA close), [ADR-HXB-0005](../../../docs/hexide-bd/adr/ADR-HXB-0005.md) (cron)
- Records: [REQ-HXB-0001](../../../docs/hexide-bd/requirements/REQ-HXB-0001.md) (assign names the pour assignee), [REQ-HXB-0002](../../../docs/hexide-lite/requirements/REQ-HXB-0002.md), [REQ-HXB-0003](../../../docs/hexide-lite/requirements/REQ-HXB-0003.md), [REQ-HXB-0005](../../../docs/hexide-lite/requirements/REQ-HXB-0005.md), [NFR-HXB-0001](../../../docs/hexide-lite/requirements/NFR-HXB-0001.md) (close hook)
