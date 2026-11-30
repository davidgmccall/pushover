# Phase 16h.3 — Packaging CI

Both GitHub Actions and GitLab now run a separate packaging job on Linux
x86_64 for each of Python 3.13 and 3.14. Existing regression/coverage jobs
are unchanged. The shared `packaging_ci.bash` script is also runnable locally.

Run `bash packaging_ci.bash` from the Pushover checkout. It requires network
access during tool bootstrap (official GitHub release and PyPI), Python with
venv, curl, tar, and sha256sum. It does not install anything into the production
interpreter or read personal notification configuration. The runner pins pip
26.3 and Setuptools 84.2.1, matching the locally audited Phase 16h.2c toolchain.
These are reviewed pins, not a fresh vulnerability audit on each CI run.
Gitleaks 8.30.1 is downloaded from the official release and its Linux x64
archive is verified against the published SHA-256 asset digest:
https://github.com/gitleaks/gitleaks/releases/expanded_assets/v8.30.1

The build and install utilities are reused from earlier phases. A fresh private
working copy contains only the six approved build inputs and the two utilities.
The build utility scans the inputs, source archive, wheel and rebuilt wheel,
checks allowlists and compares wheel members. The install utility verifies
checksums, uses a fresh virtual environment for each artifact, installs from the
local wheelhouse without an index, simulates notifications with socket/DNS guards,
and tests uninstall. The runtime guard is not an OS network sandbox.
The temporary workspace is removed at exit. Only after all checks pass are
artifacts copied into a fresh `dist/ci-packaging-*` directory and checksums
verified again. Existing builds remain untouched. Both CI platforms upload
those outputs on success, named by Python version, with seven-day retention.
No release publication or PyPI upload is performed. The two original regression
jobs remain independently required for release approval; coverage reports remain
separate from distribution artifacts.

Validation in the assistant environment: Bash syntax and YAML parsing passed;
existing regression job definitions unchanged; reconstructed Pushover suite
43 tests and 100% statement/branch coverage on Python 3.13.5. A disposable
mock runner checked success, failed runtime probe and invalid scanner checksum
handling (no output publication on failure). Actual pinned tool downloads,
Gitleaks and end-to-end packaging on the hosted runners were not executed here.
The real package inputs and license must be present in the local checkout.
