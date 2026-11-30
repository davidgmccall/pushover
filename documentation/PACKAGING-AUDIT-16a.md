# Phase 16a — Pushover packaging architecture audit

Date: 2026-11-30. Released baseline: v1.0.1 (commit 254a588 as reported by the maintainer). The runtime source and tests were reconstructed from the previously supplied incremental archives through Phase 15b.4, not fetched from the tagged repository. The actual local LICENSE and final README edits were not supplied in those archives; verify them before packaging.

## Verified baseline

Python 3.13.5, coverage 7.13.3: 37 tests passed; 217 statements and 60 branches, all covered. The existing suite installs socket and DNS guards and uses fake credentials and simulated HTTPS. No production credentials, notification counters, or live notification service were accessed. No production source files were changed in this phase.

## Source audit

- `pushover.py` is a single standard-library runtime module; there are no third-party runtime requirements. It imports `fcntl` and uses POSIX file flags, so Linux is the initial supported platform. Existing hosted test matrices target Python 3.13 and 3.14.
- `from pushover_secrets import APP_TOKENS, NAME_TOKENS, USER_KEY` is eager; even import and CLI help require private configuration. `pushMessage` captures `USER_KEY` as a default argument at import time. Installing a wheel without the separate secrets module does not currently provide a usable import. Editable installation alone does not solve private configuration for a non-editable wheel.
- `main(argv=None)` is already a suitable console entry point (`pushover:main`), with an explicit argument convention that includes the program name. Preserve direct script execution and `python -m pushover`.
- Keep the existing five positional argument slots of `pushMessage`, aliases and default-application selection, successful return behavior, and existing exit codes. Preserve `PushOverUnbufferedLogger` and existing public helpers. A deferred credential lookup may require changing the literal default value shown by signature introspection; document and test that distinction.
- Storage resolution and metadata file names are independent of the checkout: preserve local, shared, automatic Dropbox and disabled modes, existing private paths and suppression counters. No migration of runtime state is necessary solely for packaging.
- Both display integration suites currently load the single source file by `importlib.util.spec_from_file_location`, using `PUSHOVER_TEST_SOURCE` and a synthetic `pushover_secrets` module. Retain these tests and add independent installed-module tests outside the checkout. Existing source-only coverage can pass even when an installed wheel is broken.
- Existing `.gitignore` excludes credentials, logs, state, build outputs and egg-info, but Git ignore rules are not a distribution manifest. The release preparation scripts and historical documentation are not required runtime files.

## Recommended architecture

Use setuptools with declarative `pyproject.toml`, explicit `py-modules = ["pushover"]`, and `pushover = "pushover:main"` as a console entry point. Keep the single-module layout rather than introduce a package directory. Use a distinct distribution name candidate `dgm-pushover` (not a claim of PyPI availability), with import name `pushover`. Keep version metadata in one authoritative project field, using 1.1.0 as the eventual release candidate. Initially declare Python >=3.13 and Linux support, consistent with verified versions; do not promise older or native Windows compatibility without tests. Installation is from the checkout or a locally built wheel; no PyPI upload is planned.

Design private configuration separately from packaging. In a later phase support an explicit external private configuration path (e.g. PUSHOVER_CONFIG_FILE), retain legacy importable `pushover_secrets` compatibility, and resolve credentials only when needed. Specify deterministic precedence and fail closed on malformed explicit configuration; missing configuration must not prevent import or --help. Preserve existing mappings, aliases and defaults. If loading a Python configuration file, document that it is executable trusted code. Keep that file outside the installed distribution. Never print credential values. Do not remove `local-pushover.pth` until the alternative is verified from outside the repository with the exact interpreter used by the applications.

## Distribution safeguards

Use explicit module selection and an audited source-distribution manifest. Include only necessary runtime source, build metadata, README and MIT LICENSE (and any intentionally selected nonsecret examples/tests). Inspect actual wheel and sdist member lists and scan extracted contents; test with synthetic ignored private files present to detect accidental inclusion. Reject any real secrets, .env files, logs, metadata, caches, local launchers, credentials or private deployment configuration. Do not package all tracked files by default. Build with an isolated environment and rebuild from the sdist; verify wheel installation in another clean environment outside the checkout. Check installed metadata, import origin, CLI help, and mocked sends; guard DNS and sockets in tests. Audit build dependencies as well as the empty runtime dependency set.

## Sequence

16b: declarative metadata and explicit distribution file selection; verify MIT license and distribution naming. 16c: external configuration and editable install, retaining legacy imports and source entry points. 16d: wheel and sdist builds and file inventory/credential scans. 16e: isolated wheel and editable installation regression, including missing configuration and mock-only sends. 16f/g: migrate both display applications and retire the manual .pth only after successful origin checks and manual startup. 16h: full coverage, security and hosted CI verification. 16i: publish 1.1.0 after release review. The already published v1.0.1 tag is not modified.
