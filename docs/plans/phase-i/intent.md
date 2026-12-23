# Phase i intent

Hot-fix phase (root hxd-l1vs, base 985be9d4750c6ada6b2bc42c446813326f0c8bdb).

- hxd-kjqm: `plugins/hexide-bd/tests/test_phase_template.py` pins the exact `start()` command list; atm-bd 0.26.1+ adds the base `queues-reminder` command, so pytest fails on atm-bd >= 0.26.1. Assert the register commands are exactly task.close, task.assign, task.start in that order, and that nothing else is returned except the base queues-reminder (arch-hex ruling, 20 Dec).

Out of scope: publish and prerelease (hot-fix ends at the merge into develop).
