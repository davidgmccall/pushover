# Phase 15a.14 — Combined regression and security verification

## Reconstructed source regression

The supplied incremental archives were assembled through picture-frame 15a.13e
(including the 15a.12a pipe repair), Holiday_display 15a.13e, and Pushover 13.
The Python tests were run with Python 3.13.5, coverage branch measurement,
and Xvfb for Holiday_display. The display projects used the supplied Pushover
backend with simulated network requests. No live credentials or production
notifications were used for validation.

| Project | Tests | Statements | Branches | Missing statements | Partial branches | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| Pushover | 37 | 217 | 60 | 0 | 0 | 100% |
| Picture-frame | 385 | 3223 | 882 | 0 | 0 | 100% |
| Holiday_display | 855 | 5623 | 1712 | 0 | 0 | 100% |
| Total | 1277 | 9063 | 2654 | 0 | 0 | 100% |

All three Python suites exited successfully. Picture-frame includes the isolated
real Node process pipe regression test. The complete production GUI and server
were not launched. JavaScript tests were not rerun in this environment because
the installed Express dependency is absent. The last user-reported JS result was
21 passing tests and 100% line, branch and function coverage, before the pipe fix.
The local Python 3.14.4 statement counts have differed from the reconstructed
Python 3.13.5 counts; the cause has not been established.

## Security acceptance criteria

- Normal Bandit scans: zero outstanding findings in all three repositories.
  Individually reviewed annotations remain documented, not globally disabled.
- Current-source Gitleaks: zero findings in all three repositories.
- Historical Gitleaks: zero outstanding findings after the exact historical
  fingerprint exclusions (3 for picture-frame, 8 for Holiday_display). The user
  confirmed revocation of both genuine historical tokens. No history rewrite.
- Python and JavaScript dependency audits: zero known vulnerabilities.
- Staged and unstaged Git whitespace checks: clean.
- Review intended public file inventory, Git status, README and release metadata.
- Confirm actual application startup and normal display and web controls.

A separate local verification script is supplied alongside this archive. It
runs all automated checks, creates coverage reports, aggregates failures, and
avoids launching the production GUIs. It assumes the three repositories use the
same Python installation; separate environments require separate audits. It
requires the existing local audit tools, installed project dependencies, and
Node. It is syntax-checked but has not been run end-to-end on the user's machine.
The normal scans respect the existing targeted annotations and fingerprints;
manual review of those exceptions and the public file inventory remains needed.

Bandit, Gitleaks and pip-audit are not installed in the reconstruction environment.
Current-source and historical scans after the latest changes, final dependency
audits, actual startup, and hosted CI remain local verification requirements.
No commits, pushes, history rewrites, or release tags were created in this phase.
