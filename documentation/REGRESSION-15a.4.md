# Phase 15a.4 — Combined regression verification

Fresh test execution using Python 3.13.5 and coverage branch measurement. Holiday_display used Xvfb and the Phase 15a.1–15a.3 updates. Both applications used PUSHOVER_TEST_SOURCE pointing to the Pushover source checkout.

| Project | Tests | Statements | Branches | Coverage | Test time (s) |
|---|---:|---:|---:|---:|---:|
| Pushover | 37 | 217 | 60 | 100% | 0.384 |
| Picture-frame | 372 | 3184 | 868 | 100% | 5.480 |
| Holiday_display | 855 | 5623 | 1712 | 100% | 6.693 |
| Total | 1264 | 9024 | 2640 | 100% | — |

All suites returned OK, with zero missing statements or partial branches. No production source changes in this phase. Integration tests use simulated HTTPS and synthetic credentials. No live notification, physical reboot, hardware, browser UI, local Python 3.14.4, hosted CI or final security scan was verified in this phase.

Next: confirm Bandit (including review of suppressions), Gitleaks, dependency audits and whitespace checks before publication.
