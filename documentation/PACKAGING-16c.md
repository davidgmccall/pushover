# Phase 16c — Deferred credentials and editable installation

## Changes

- Defer private configuration until the first send, default-application lookup or explicit access to a legacy credential attribute. Imports and CLI help do not load configuration.
- `PUSHOVER_CONFIG_FILE`, when set, must resolve to an absolute path to an existing `.py` file (`~` is expanded). It takes precedence over `pushover_secrets` on the Python search path; failure does not fall back. Treat configuration as trusted executable Python, not a data-only format. Use a private directory (0700) and file (0600), including protection of any generated `__pycache__`.
- The loader serializes initialization and caches the first successful configuration for the process. Failed initialization can be retried. Restart all cooperating processes after configuration changes. Configuration should not recursively access Pushover credentials while loading.
- Keep the original `pushMessage` argument names and positions. The omitted recipient key is now resolved lazily; explicitly passed recipient values are still passed through. API and CLI default aliases remain distinct (`framepi` and `dropbox`). The legacy module attributes remain accessible on demand.
- Missing configuration and ordinary loading errors report a generic diagnostic and use exit code 213 (the API raises `SystemExit`; the default CLI path returns 213 to its entry point). No notification or metadata activity is attempted on loading failure.
- Existing test fixture retains synthetic configuration throughout each test. The script-entry test no longer prints the mock successful delivery message. Six new tests exercise the lazy loader, error handling and explicit recipient override.
- Apply `documentation/README-16c.patch` to the existing README using `git apply --check` followed by `git apply`. It targets installation and credential guidance, leaving existing badges and historical results intact. If the check fails, review the patch against local edits instead of replacing the README.

## Installation and migration

Apply Phase 16b first. Run the usual `./pushover_test.bash`, then `python3 -m pip install -e .`. This installs development version `1.1.0.dev0` as `dgm-pushover`, with import `pushover` and console command `pushover`. The pip operation can obtain the declared build dependencies; runtime dependencies remain empty. Verify module discovery and help from a directory outside the checkout. Keep the old manual `local-pushover.pth` until the display application migrations, and keep existing private credentials in place. Moving credentials is optional at this stage. Set an external path in the environment of each application if using external configuration. Never commit private credentials or caches.

## Validation

Reconstructed source from supplied incremental archives; Python 3.13.5, Setuptools 82.0.1. Full Pushover suite: 43 tests, 263 statements, 74 branches, 100% coverage. Offline benchmark: 100 calls each for local unique, local duplicate and disabled unique, respectively 100, 1 and 100 simulated requests; file descriptors unchanged at 6 in each case. Four existing picture-frame integration contract tests passed using the updated backend.

Editable build and install succeeded using a disposable virtual environment with system site packages enabled and Setuptools copied from the available development environment for an offline build; no manual Pushover `.pth` or PYTHONPATH was used. An initial offline installation attempt lacked the build backend, resolved by supplying Setuptools. Tested import, distribution metadata, console help, module help, missing configuration exit 213 and a simulated delivery using an explicit external config path, all outside the checkout. The fixture uses a placeholder license; it is not a release distribution. README patch checked and applied against the reconstructed post-15b.2 wording with an independent sample badge.

No live notifications, actual user credentials, full Holiday_display suite, hosted CI, Bandit or Gitleaks scans were exercised in this phase. Full isolated wheel installation and security checks follow in Phases 16d–16h. Local Python 3.14 results and the actual repository README remain to be verified. No commit, push, tag or release is performed by this archive.
