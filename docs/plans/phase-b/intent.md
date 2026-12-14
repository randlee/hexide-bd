# phase-b intent

Started by arch-ai 01M9TKQ74S1KQ7MC5TRKK1KKQK: "plan/pour the next hexide phase (next letter): adapt to 0.25.25, .60 (P1 stubs exec .atm-bd/python), .55-.59, .27, held work, arch-hex beads."

Rand's words this phase delivers:

- 13 Dec 19:38 PT: "a) Ability to fix issues and swap broken parts with minimum down-time. b) full validation process from atm-bd-orchestration for both atm-bd-lite and hexide-bd-lite/-swarm".
- 13 Dec 19:05 PT (via arch-ai): "bash is banned on all skill work everywhere."
- Ruling (b), via arch-ai: atm-bd 0.25.25 writes template copies into the repo under `.atm-bd/<profile>/templates/` until the sc-compose drop-in ships (ANC-140).

Items:

- W1: hexide stubs and templates follow the atm-bd 0.25.25 layout; nothing reads `.atm-bd/python` (.60, H7-1/H7-2). Land 2cf6460 for .58/.59 rather than redo it.
- W2: installed references name only installed paths (.55-.57); the retrospective lists cancelled beads correctly (.27).
- W3: arch-hex's removals (hxd-d3za, hxd-mzu6, hxd-udbo, hxd-scit); every test patch of atm-bd internals links an atm-bd issue or is removed (hxd-rc71).
- W4, after atm-bd phase b: S3 site-stack move, hxd-188i re-scoped to atm-bd's shared verify (no hexide validation code), H7b dogfood run.
- Decision for Rand: replace the bash in skills (hexide-report-render.sh into an `atm-bd phase-report` subcommand, and the rest of the 13 Dec inventory).
