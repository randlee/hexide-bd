# hexide-lite wave flow

Status: design draft for Rand. No code. Source: Rand 16:58 PT, 2 Dec 2026, relayed by arch-ai (01M8WPJTQ0QJ6NDNG67HKCANYJ). It reuses the lite graph (atm-bd ADR-ABD-0004, PR #43): finding beads with fix/qa rounds, wave-to-wave blocking, and cron bottom-up close. **How hexide reaches closure is open** (section 4).

## 1. Rand's rules (16:58)

1. Beads are poured continuously while work runs, not all up front.
2. lite picks the dev agent by level (fast, normal, hard). Swarm picks by crate, with level and model set at pour; swarm is otherwise the same flow.
3. Every wave gets a Hexide review and a quality-mgr review.
4. Reviewers pour their findings as beads in wave n.
5. The architect (hexide agent) triages all of wave n's findings into wave n+1's dev graph.
6. Final-wave findings must be small, focused and verifiable per bead, or the phase never converges.

## 2. Wave flow

```mermaid
flowchart TD
  pour["Pour wave n dev beads<br/>(level set at pour)"] --> dev["Cron assigns ready dev beads<br/>agent by level: fast / normal / hard"]
  dev --> close["Dev commits, closes bead, closes task<br/>(dev/fix close hook, ADR-ABD-0003)"]
  close --> devdone{"All wave n dev beads closed?"}
  devdone -->|"no"| dev
  devdone -->|"yes"| reviews["Hexide review + quality-mgr review<br/>(run in parallel)"]
  reviews --> findings["Reviewers pour finding beads in wave n"]
  findings --> triage["Architect triages every finding"]
  triage -->|"blocking finding"| fix["Fix bead + QA bead in wave n+1<br/>(lite fix rN / qa rN shape)"]
  triage -->|"non-blocking finding"| defer["Finding blocks the phase bead<br/>(lite shape)"]
  triage -->|"declined"| declined["Finding closed with the reason"]
  fix --> next["Wave n+1 dev graph poured<br/>(wave n blocks wave n+1)"]
  next --> converge{"Closure? (OPEN)"}
  converge -->|"not yet"| dev
  converge -->|"yes"| phaseclose["Cron closes bottom-up:<br/>qa / fix, then finding, wave, phase"]
  classDef open fill:#fef0c7,stroke:#b54708
  class converge open
```

## 3. Bead graph

Solid arrows are parent-child; dotted arrows are blocks. It is the lite graph with waves in place of sprints, two review beads per wave and a triage bead.

```mermaid
flowchart BT
  phase["phase bead"]
  w1["wave 1 bead"]
  w2["wave 2 bead"]
  d1["dev beads (wave 1)"]
  hr1["Hexide review (wave 1)"]
  qm1["quality-mgr review (wave 1)"]
  t1["triage (wave 1, architect)"]
  fb["finding bead (blocking)"]
  fn["finding bead (non-blocking)"]
  f1["fix r1 (wave 2)"]
  q1["qa r1 (wave 2)"]
  f2["fix r2 (wave 3)"]
  q2["qa r2 (wave 3)"]
  w1 -->|"child of"| phase
  w2 -->|"child of"| phase
  d1 -->|"child of"| w1
  hr1 -->|"child of"| w1
  qm1 -->|"child of"| w1
  t1 -->|"child of"| w1
  fb -->|"child of"| phase
  fn -->|"child of"| phase
  f1 -->|"child of"| fb
  q1 -->|"child of"| fb
  f2 -->|"child of"| fb
  q2 -->|"child of"| fb
  d1 -.->|"blocks"| hr1
  d1 -.->|"blocks"| qm1
  hr1 -.->|"blocks"| t1
  qm1 -.->|"blocks"| t1
  t1 -.->|"blocks until closed"| w2
  f1 -.->|"blocks"| q1
  q1 -.->|"failed fix: new round"| f2
  f2 -.->|"blocks"| q2
  fn -.->|"blocks"| phase
```

Notes:
- **Where a finding lives:** a finding is a child of the phase, as in lite, so it survives the wave that found it. Its fix and QA beads are also tagged with the wave they run in, which is how the triage puts them into wave n+1's dev graph.
- **Agent choice:** set at pour by a `level:` label on lite (fast, normal, hard). Swarm sets `crate:` plus level and model.
- **Close:** cron closes bottom-up as in lite: a finding closes when its last QA round passes, a wave when all its children close, and the phase when its waves and findings close.

## 4. Open: how hexide reaches closure

This is open for Rand. These are the candidates seen so far, with no pick made:

- **A. Zero blocking findings.** Stop when a wave's two reviews pour no blocking finding. Non-blocking findings stay on the phase for the phase-ending review.
- **B. Converging finding size.** From wave k on, triage accepts a finding only if it is small, focused and verifiable per bead (rule 6). Anything else is declined, or goes to the phase as non-blocking.
- **C. Wave budget.** A fixed maximum number of waves, after which the remaining findings go to the lead.

Questions that also need an answer:
1. Does `qa rN` mean a QA bead per fix, or does wave n+1's quality-mgr review verify wave n's fixes? (lite has one QA bead per fix round.)
2. Does the triage bead's output need to be a bead set that cron can check, so that "wave n blocks wave n+1" closes without the architect?
