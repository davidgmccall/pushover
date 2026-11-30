# Phase 16h.2 — Packaging and source security audit

## Scope

The Phase 16h.1 local run reported 43 Pushover, 385 picture-frame, 855
Holiday_display Python tests and 21 JavaScript tests passing, with no skips
or failures and 100% measured coverage. This phase audits the changes to
packaging and the proposed public files; it does not rerun those regressions.

From the Pushover checkout, run:

```bash
./verify-security-phase16h.2.bash dist/audited-1.1.0.dev0-a32amtym
```

The path identifies the previously audited distributions whose SHA256SUMS will
be verified. The existing Phase 16d builder also builds and audits a fresh
pair from the current source in a new `dist/audited-*` directory. It compares
wheel member contents against a wheel rebuilt from the sdist. Existing
archives are preserved. No installation, notification, Git staging, commit,
remote push, or configuration change is performed by the audit runner.

## Checks and boundaries

- Git-visible packaging file inventory, including documentation probes.
- Pushover ignore policy and tracked private/generated file detection.
- Private temporary snapshot of tracked and nonignored untracked working-tree
  files, refusing symlinks and special files. Deleted files are reported.
- Bandit on public Python files, excluding tests, benchmarks, coverage output
  and webserver dependencies as in Phase 15. Unlike that phase, the scan
  explicitly includes new public packaging and documentation utilities.
- Gitleaks current snapshot with an explicit empty fingerprint ignore file;
  historical scans retain the reviewed repository-specific exclusions.
- Git status and staged/unstaged whitespace checks.
- npm audit, production Python purelib audit, and separate build-venv purelib
  audit. Dependency queries may require internet access; these are checks
  against known vulnerabilities, not a proof of security.
- Existing artifact checksum verification with strict artifact names and
  fresh distribution validation via the Phase 16d utility.

The snapshot is of working-tree bytes, not a frozen staged commit. A final
staged-tree scan and review remain required before publication. Ignored files
are not included, so confirm all intended public files are visible. The
inventory is an expected-path check, not a full allowlist of all changes;
review `git status` before staging. The obsolete README-16f.patch need not be
published once the README migration is complete. Do not add a broad exception
for the entire picture-frame documentation directory.

## Credential-loading review

The Phase 16c loader is lazy, caches successful configuration under a thread
lock, and suppresses exception details when loading fails. It uses an explicit
absolute `.py` path if PUSHOVER_CONFIG_FILE is set; otherwise it imports the
legacy pushover_secrets module. Both are executable Python and therefore
trusted code, not an untrusted input format. Keep the file and its containing
path under trusted user control and use restrictive permissions (0700 private
directory and 0600 file where appropriate). The loader does not enforce
ownership/mode or reject symlinks; the explicit path and legacy import search
path must be trusted. Restart the process after credential changes. Do not
print or attach credential file contents. Notification titles/messages are
still logged by design, so logs and suppression state should remain private.
The distribution manifest and builder allowlist exclude private credentials.

The packaging utilities use explicit executable paths/argument vectors and
avoid a shell for Python subprocess calls. The offline probes use assertions
for regression conditions and simulated transport; these may trigger Bandit
B101, and new helpers may trigger other findings. Treat them as review items,
not automatically as vulnerabilities or automatic exclusions. A nonzero scan
result blocks the aggregate PASS. Do not blanket-suppress new findings. Review
local Bandit source excerpts for sensitive content before sharing output.

## Tool requirements

Defaults: `~/.cache/picture-frame-audit/bin/{bandit,pip-audit}`,
`~/.local/bin/gitleaks`, `~/.cache/pushover-build/bin/python`, `python3`, Git,
and npm. The runner supports PUSHOVER_REPO, FRAME_REPO, HOLIDAY_REPO, AUDIT,
GITLEAKS, BUILD_PYTHON and PYTHON overrides. The existing distribution builder
itself still expects Gitleaks at `~/.local/bin/gitleaks`. Use Bash. No new
production Python dependencies are required.

## Validation of this increment

Bash syntax and aggregate pass/fail control flow were tested with three
minimal disposable Git repositories, fixture archives and simulated scanner,
build and dependency-audit executables. Tests verified the exclusion of a
synthetic private credential and dist directory from the source snapshot,
explicit current-scan fingerprint handling, nonzero scanner exit propagation,
checksum tampering rejection, and ignored expected-file detection. These
fixtures do not establish that the actual security scans or fresh build pass.
Actual local execution and review of findings remain required.
