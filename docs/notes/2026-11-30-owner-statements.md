# Owner statements for hexide-bd, 30 Nov 2026

Verbatim, with Pacific time. These are the source for anchors and records; nothing here is reworded. Statements from the same day about the atm-bd profile, agent names and the close hook are reflected in `plugins/hexide-bd/skills/hexide-swarm/references/atm-bd-profile.md`.

## 13:12: what lives where, and the two orchestration skills

"can we move the hexide orchestration skill work i.e. planning, swarm to hexide-bd which will reference crate in atm-bd?  leave hexide architecture guidelines and any hexide skills which do not involve atm/bd.  i.e. a writing deterministic tests skill/guide would belong on hexide.  if hexide-bd references documents from hexide:  a) they should land in the same place on destination repo. b) hexide-bd installer or packager would pull from hexide repo."

"Additional hexide-bd notes/anchors/records:  I see 2 orchestration skills hexide-lite and hexide-swarm.  hexide-lite would be what ai-lead is prototyping today.  running hexide process w/ no agent spawning.  hexide lite would be for easy, small tasks or phases where user want's slower more hands-on control.  I expect hexide-lite would include a small cron which did simple agent dispatch of any bd assigned as a team-mate automatically (I would expect the hexide-swarm cron to include this + more advanced swarm checks).  hexide-lite can be installed side-by-side w/ hexide-swarm and user selects which to use.  hexide-planning would create a plan that would work for both."

## 11:32: the shared tool

"We will be rewriting queues, cron, console following hexide patterns.  Do not copy the mess from atm-bd without an architecture review first"

## 09:32: the task-close hook

"ATM task close hook would a) verify bd closed (or reject) b) check bd ready for another task 'atm task assign <agent> bead-id'"

## 11:27: the shared interface

"I would like to define the shared atm-bd tool interface necessary to support atm-bd-lite and hexide-bd orchestration we are defining now."

## 08:50: size of the cron and the close hook

"Cron and atm-task-close hooks must be written for hexide, atm-bd cron and task-close hooks are massively overcomplicated in atm-bd.  This is a place setting limit ~100 lines would have served us."

## 09:11: simplicity and state

"We must keep the system simple so lead, architect, human understand easily.  Tracking state in files is a recipient for overcomplication."

## Open, raised by these statements

- The approved phase file says `profile = "hexide"`. With two orchestration skills installed side by side, the profile name is presumably what selects between them (`hexide-lite`, `hexide-swarm`). Not decided.
- Which parts of the cron are shared by lite and swarm, and where that shared part lives.
- The installer or packager that pulls referenced documents from `hexide`.
