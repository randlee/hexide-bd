# hexide-bd: Hexide context

Hexide is an opinionated architecture; it is the guidebook (`plugins/hexide-bd/resources/hexide/`). What correct is here (Rand, 15 Dec):

1. Prompts and skills are concise, with no extraneous prose. They follow [synaptic-canvas's skill and agent guidelines](https://github.com/randlee/synaptic-canvas/blob/develop/docs/claude-code-skills-agents-guidelines.md) and pass atm-core's `prompt-rewrite-judge` skill (`.claude/skills/prompt-rewrite-judge/SKILL.md` in atm-core).
2. Hooks refuse only where their diagrams say; outside a running hexide phase they are not-applicable. They match their documented diagrams (`plugins/hexide-bd/diagrams/`). No hook changes without owner approval.
   Hook rules: [hook-strategy.md](../../plugins/hexide-bd/diagrams/hook-strategy.md). Hook and cron document index: [hooks-cron-reference.md](../../plugins/hexide-bd/diagrams/hooks-cron-reference.md).
3. Hexide's primary goal here is to optimize code maintainability for fast, efficient phase work.
4. There are no questions about what correct is: no conflicting records, no gaps, no excess.

Everything else: `.claude/project/quality-policy.md` (records, validation, reviewers, naming) and `docs/architecture.md` (layers). Edit only `plugins/`; `atm-bd install` generates the harness and `.atm-bd/` copies. Consumers: every repository that installs `hexide-bd-lite` or `hexide-bd-swarm`.
