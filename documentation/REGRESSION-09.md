# Phase 9 — Offline performance baseline

No production code changes. Added an offline benchmark and integrated it into
pushover_test.bash. Python 3.13.5: 34 tests passed, 215 statements and 60 branches,
100% combined coverage. Bash syntax passed.

500 iterations per scenario: local unique 0.984 s, local duplicate 0.840 s,
disabled unique 0.337 s. Descriptor count 6 to 6 in each scenario. Mocked API
requests 500, 1, 500 respectively. Traced peak memory 1107.5, 1086.1, 982.6 KiB.
Retained memory is not proof of a leak; longer runs and allocation attribution
are needed. Timings include tracing overhead and depend on filesystem speed.
Separate-process stress, power-loss and distributed Dropbox tests remain open.
Python 3.14 and browser launch not verified here.
