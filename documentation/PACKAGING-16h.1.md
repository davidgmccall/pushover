# Phase 16h.1 — Combined installed-backend regression

Run from the Pushover checkout after completing Phases 16f and 16g:

```bash
./verify-projects-phase16h.1.bash
```

Prerequisites: Python with the three projects' dependencies and coverage installed, the editable `dgm-pushover` distribution, legacy `local-pushover.pth` retired, both offline probes from phases 16f/16g present, Xvfb, Node and installed webserver npm dependencies. Optional overrides: `PYTHON` (one executable), `PUSHOVER_REPO`, `FRAME_REPO`, `HOLIDAY_REPO`. The default repository paths match the local development layout. Run with Bash on Linux.

The preflight checks distribution version against pyproject.toml, editable metadata, expected resolved module origin using isolated Python, and absence of the old named `.pth` file from standard site locations. The probes check installed-module behavior in fresh processes. They currently expect development version 1.1.0.dev0, as in Phase 16f/16g; update those probes at release-version promotion.

The runner passes the resolved installed module path as `PUSHOVER_TEST_SOURCE` to the existing source-file contract tests. It does not claim these direct-loading tests themselves exercise import discovery: the separate installed-module probes cover that behavior. Python suites run with per-suite temporary HOME and XDG directories, an invalid explicit credential path, disabled metadata storage by default, and the existing synthetic-credential/mocked-transport tests. This is not an OS-level network sandbox. It does not load actual credentials intentionally or launch production applications. Tests may use local network operations; do not run untrusted tests. The runner writes coverage reports (HTML/XML and .coverage) in the project directories, and removes its temporary test homes and logs. It does not change Git, install dependencies, or change the `.pth` file. If a prerequisite fails, fix it separately; the script does not perform automatic recovery or modification of environments.

Expected minimum test counts: Pushover 43, picture-frame Python 385, Holiday Display 855, picture-frame JavaScript 21. Require no skipped or expected-failure Python tests, no failed/skipped/cancelled/todo Node tests, and 100% Python statement/branch and JS line/branch/function coverage. The Python coverage threshold uses each project's existing configuration; JS delegates to `webserver/coverage.bash`. The combined script reports nonzero if any check fails. Security audits, actual credentials and production startup checks remain separate.

## Validation of this delivery

In reconstructed source fixtures with Python 3.13.5 and an editable distribution, both offline installed-module probes passed. Pushover: 43 tests, 263 statements, 74 branches. Picture-frame: 385 tests, 3,223 statements, 882 branches. Holiday Display: 855 tests, 5,623 statements, 1,712 branches. All had zero skips and 100% measured statement/branch coverage. The actual webserver JavaScript suite could not be run because Express and its dependencies were not installed and the offline npm cache was incomplete. The runner correctly failed this prerequisite. A separate disposable 21-test Node fixture passed the JavaScript counter/coverage helper; an intentionally skipped test was rejected. The runner also rejected a test legacy `.pth` file before starting regressions. Bash syntax checked. The Python dependency fixture uses a test-only path file for the container's dependencies, not the legacy Pushover path. Local Python 3.14.4 results and actual webserver coverage remain to be confirmed. No production source changes.
