# Pushover Python Utility

[![GitHub CI](https://github.com/davidgmccall/pushover/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/davidgmccall/pushover/actions/workflows/tests.yml)
[![GitLab CI](https://gitlab.com/davidgmccall-group/pushover/badges/main/pipeline.svg)](https://gitlab.com/davidgmccall-group/pushover/-/pipelines)
[![Coverage](https://gitlab.com/davidgmccall-group/pushover/badges/main/coverage.svg)](https://gitlab.com/davidgmccall-group/pushover/-/pipelines)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)


[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

<!-- phase-15b.2-verification:start -->
![Recorded Python tests](https://img.shields.io/badge/recorded%20Python%20tests-43%20passing-brightgreen)
![Recorded Python coverage](https://img.shields.io/badge/recorded%20Python%20coverage-100%25-brightgreen)

Latest recorded local verification (2026-11-30, Python 3.14.4, development version): **43 Python tests passed**, 263 statements and 74 branches covered (100%). These are recorded results, not live CI status. See the [changelog](documentation/CHANGELOG.md).
<!-- phase-15b.2-verification:end -->

<!-- phase-15b.3-release:start -->
![Package version](https://img.shields.io/badge/package%20version-1.1.0-blue)

**Release version:** `1.1.0` (release tag available on both mirrors). See [release preparation](documentation/RELEASE-16i.1.md).
<!-- phase-15b.3-release:end -->

A lightweight Python command-line utility and reusable module for sending [Pushover](https://pushover.net/) notifications from scripts, automated jobs and applications such as Holiday Display.

## Features

- Send notifications using the Pushover HTTPS API.
- Select applications by name or registered application token.
- Default notification titles to the local hostname.
- Suppress repeated messages and enforce per-application message limits.
- Persist message counters in JSON files, optionally synchronized through Dropbox.
- Rotate log files and flush diagnostic output immediately.
- Use from the command line or import into another Python application.
- No third-party Python packages required.

## Installation

<!-- phase-16i.1-wheel -->
For a normal installation, download the verified wheel and its `SHA256SUMS` from the project release pages when available, verify the checksum, and install the wheel using your application interpreter:

```bash
python3 -m pip install /path/to/dgm_pushover-1.1.0-py3-none-any.whl
python3 -m pushover --help
```

### Install directly from GitHub or GitLab

Use Python 3.13 or later (tested on Linux with Python 3.13 and 3.14), Git,
and pip in a virtual environment or the intended application environment.
Choose one of the following commands; PyPI publication is not required.
The build may download setuptools (84.1.0 or newer).

**GitHub (latest default-branch source):**

```bash
python3 -m pip install "git+https://github.com/davidgmccall/pushover.git"
```

**GitLab (latest default-branch source):**

```bash
python3 -m pip install "git+https://gitlab.com/davidgmccall-group/pushover.git"
```

For reproducible release selection, use a release tag instead (choose either mirror):

```bash
python3 -m pip install "git+https://github.com/davidgmccall/pushover.git@v1.1.0"
python3 -m pip install "git+https://gitlab.com/davidgmccall-group/pushover.git@v1.1.0"
```

Verify the installation:

```bash
python3 -m pip show dgm-pushover
python3 -m pip check
python3 -c 'import pushover'
python3 -m pushover --help
```

A Git installation builds from source; it is not the checksum-verified release
wheel. For audited deployments, prefer the published wheel and verify its
SHA-256 checksum. To upgrade to a newer released version, select its tag and
add `--upgrade`. An unchanged package version may require
`--force-reinstall` to refresh development code.

### Public installation release checks

Maintainers can verify both public mirrors and the current release tag from
fresh environments after publishing and synchronizing them:

```bash
PYTHON=python3.13 bash verify_git_install.bash all both
PYTHON=python3.14 bash verify_git_install.bash all both
```

Selectors: `main|release|all` and `github|gitlab|both`.
The expected package version comes from the checkout's `pyproject.toml`.
HTTPS tests disable interactive Git authentication and credential helpers.
Network-dependent checks run separately from ordinary CI.
See [Phase 17 verification](documentation/GIT-INSTALL-17.md) for recorded results.

### Development installation

The package is not published to PyPI.

Clone this repository and install it in editable mode with the Python interpreter used by your applications (Python 3.13 or later on Linux):

```bash
python3 -m pip install -e .
python3 -m pushover --help
```

The distribution is named `dgm-pushover`; its Python import and installed console command are both `pushover`. Direct execution of `pushover.py` remains supported. Importing the module and displaying help do not require credentials. Sending notifications still requires private configuration. Log and metadata directories are created automatically. Dropbox is not required. Windows is not supported natively.

## Credential configuration

The existing private `pushover_secrets.py` module remains supported. It can be placed on the Python module search path. Editable installation alone does not guarantee discovery of an adjacent private module; prefer the explicit configuration path below. For an installed copy independent of the checkout, set `PUSHOVER_CONFIG_FILE` to the absolute path of a trusted private Python file:

```bash
export PUSHOVER_CONFIG_FILE="$HOME/.config/pushover/pushover_secrets.py"
```

The explicitly configured file takes precedence over legacy module discovery. An invalid explicit path fails rather than silently falling back. Configuration is loaded on first use and cached for the process; restart applications after changing credentials or the configuration path. Failed loading can be retried. This is executable Python configuration: only use a file you control, preferably in a directory with mode `0700` and a file with mode `0600`. Keep it outside public source and distribution directories. Explicit Python file loading may create a local `__pycache__`; protect the entire configuration directory.

The following is an example using environment variables instead of hardcoded credentials:

```python
import os

USER_KEY = os.environ["PUSHOVER_USER_KEY"]

NAME_TOKENS = {
    "framepi": os.environ["PUSHOVER_FRAMEPI_TOKEN"],
    "dropbox": os.environ["PUSHOVER_DROPBOX_TOKEN"],
}

APP_TOKENS = {
    token: name for name, token in NAME_TOKENS.items()
}
```

Neither `framepi` nor `dropbox` is required. The Python API prefers `framepi` and the CLI prefers `dropbox` when present; otherwise each uses the first registered alias. Set `PUSHOVER_DEFAULT_APP` to a registered alias to override both defaults. Explicit tokens or aliases take precedence. Additional applications can be registered in both mappings. `NAME_TOKENS` maps names to tokens; `APP_TOKENS` maps tokens to names.

The environment variable names above are an example configuration, not variables read directly by `pushover.py`. Obtain your user key and application tokens from your Pushover account and configure them privately.

### Storage configuration

| `PUSHOVER_STORAGE` | Behavior |
| --- | --- |
| `auto` (default) | Use the existing Dropbox hosts directory if present; otherwise use local storage |
| `local` | Use `$XDG_STATE_HOME/pushover` or `~/.local/state/pushover` |
| `shared` | Use the directory specified by `PUSHOVER_METADATA_DIR` |
| `disabled` | Disable persistent counters and duplicate suppression across calls |

For installations without Dropbox, use `export PUSHOVER_STORAGE=local` to explicitly select local storage. For shared storage, set both `PUSHOVER_STORAGE=shared` and `PUSHOVER_METADATA_DIR` to your chosen directory. Missing metadata files are initialized automatically. Do not overwrite existing metadata files.

## Command-line usage

```bash
python3 pushover.py "Backup completed"
python3 pushover.py "Display started" --token framepi --title "Holiday Display"
python3 pushover.py "Synchronization finished" --token dropbox
python3 pushover.py --help
```

| Argument | Description | Default |
| --- | --- | --- |
| `message` | Required notification text | None |
| `--token` | Registered application alias or token | Configured default or `dropbox` if present, otherwise first alias |
| `--title` | Notification title | Local hostname |

Prefer aliases rather than raw tokens on the command line. Help does not display configured defaults or secret tokens and does not load the private configuration. Missing or unreadable credentials cause a sanitized diagnostic and exit status 213.

## Python API

```python
from pushover import pushMessage

pushMessage("Application started", app_token="framepi",
            title="Holiday Display",
            exit_too_many_duplicates=False)
```

### `pushMessage`

| Parameter | Description | Default |
| --- | --- | --- |
| `message` | Notification text | Required |
| `app_token` | Registered token or alias | Configured default or `framepi` if present, otherwise first alias |
| `user_key` | Pushover recipient key | Configured `USER_KEY`, resolved at first use |
| `title` | Notification title | Hostname |
| `exit_too_many_duplicates` | Exit on reaching the duplicate threshold | `True` |

The function sends synchronously and does not return a delivery result. It requires HTTP 200 and a JSON response with status 1 before counting a notification as accepted. Network operations use a 15-second socket timeout; connections and responses are closed. Failures exit with code 213. No automatic retries are performed.

Messages longer than 1,024 characters and titles longer than 246 characters are shortened by retaining their beginning and end with an ellipsis marker.

### Holiday Display integration

Holiday Display and picture-frame can import this module to send optional notifications. Install the distribution using the same interpreter as the display applications and make the private credential configuration available to their processes. Existing `PYTHONPATH` and legacy module-based configurations remain supported during migration.

Holiday Display also supports disabling notifications with `--no-pushover`.

## Message limits and duplicate suppression

| Setting | Value |
| --- | --- |
| `HOUR_MAX` | 13 |
| `MONTH_MAX` | 10,000 |
| Duplicate exit threshold | 10 |

These are local application limits, not a statement of the Pushover service quota.

The utility compares message text (not titles) with the last recorded message. Suppressed messages are also recorded. The consecutive duplicate counter resets on a different message or a new hour. When the threshold is reached and duplicate exits are enabled, the updated metadata is saved before exit 255.

Counters use local calendar hour and month periods, including the date and year. Existing legacy counters without period fields are retained when their hour/month keys match, then stamped with the current period on the next successful metadata write. Only accepted API requests increment sent counters. Older versions do not understand the new period fields; update all shared-state writers together.

## Persistent state and logging

| Purpose | Location |
| --- | --- |
| Message metadata | `<selected storage directory>/push_over_<name>_<digest>.json` |
| Log file | `~/.logs/push_over_<name>_<digest>.log` |

Metadata tracks hourly and monthly counts, the last message, duplicate counts and over-limit counts. Dropbox synchronization is optional; see storage configuration. Metadata writes use a private temporary file, flush and fsync, then atomic replacement. A persistent per-application `.lock` file serializes read/send/write transactions using POSIX advisory locking (`fcntl.flock`). Do not delete lock files while processes are running. This protects cooperating processes on the same Linux host and filesystems supporting flock; Dropbox synchronization does not distribute locks between computers. Shared cloud counters remain best-effort. A crash after API acceptance but before saving state can still lose a count.

### `PushOverUnbufferedLogger`

```python
from pushover import PushOverUnbufferedLogger

logger = PushOverUnbufferedLogger(
    "application.log", DEBUG=True, ALSO_STDOUT=True
)
logger.info("Application started")
```

| Option | Default | Purpose |
| --- | --- | --- |
| `DEBUG` | `False` | Enable debug logging |
| `TRACE` | `False` | Include stack information |
| `ALSO_STDOUT` | `True` | Also log to standard output |
| `CLEAR_ON_START` | `False` | Remove existing active log on initialization |

Logs rotate at 5 MiB with two backup files. Supported methods include `debug`, `info`, `warning`, `error`, `exception`, `critical` and `flush`.

## Exit codes

| Code | Meaning |
| --- | --- |
| 0 | CLI completed normally (including suppressed messages) |
| 2 | Command-line argument parsing error |
| 123 | Metadata could not be loaded |
| 213 | Other caught exception |
| 255 | Duplicate threshold reached with exits enabled |

`pushMessage` can call `sys.exit()` even when imported into another application. Callers that must remain running should account for `SystemExit`. Disabling duplicate exits does not disable the other exit paths.

## Security

Never commit real application tokens or user keys. Add the following to `.gitignore`:

```gitignore
pushover_secrets.py
.env
__pycache__/
*.pyc
*.log
push_over_*.json
```

New filenames use a sanitized application name and a truncated SHA-256 digest of the token. Existing metadata is renamed automatically when the new file does not exist. If both exist, the new file takes precedence. Update all cooperating processes before migration. Old logs, lock files, backups and cloud history may still contain token-bearing filenames; review them privately and rotate exposed credentials. New active logs, metadata and lock files use mode 0600; existing directories are not chmodded. Message contents and titles are still logged, so do not put secrets in them. Metadata and network errors omit exception text. Copy `pushover_secrets.py.example` to `pushover_secrets.py` to use environment-based credentials. Legacy aliases are optional. Metadata reads and legacy migration reject symbolic links and non-regular files; use trusted directories because parent-directory races, hard links and log rotation are not fully protected. CLI help does not print configured defaults.

## Project structure

```text
pushover/
├── pushover.py
├── README.md
├── LICENSE
├── .gitignore
├── .coveragerc
├── pushover_test.bash
├── pushover_audit.bash
├── pushover_secrets.py.example
├── benchmarks/
├── tests/
├── documentation/
└── pushover_secrets.py    # private, not tracked
```

## Development

Check syntax without sending a notification:

```bash
python3 -m py_compile pushover.py
```

For automated testing, mock HTTPS connections and use isolated temporary metadata and log directories to avoid sending real notifications or modifying production counters. Run `./pushover_test.bash` with coverage.py installed. It runs the isolated tests, reports production statement and branch coverage, generates HTML and opens it with `xdg-open`. The latest recorded local verification is summarized above.

### Offline performance benchmark

Run `python3 benchmarks/benchmark_pushover.py --iterations 500` to measure
local storage, duplicate suppression and disabled storage. The test runner
also runs this benchmark before opening the HTML coverage report. It uses
fake credentials, temporary state, real local logging and a simulated API;
network access is blocked. Timings include tracemalloc overhead and are not
live API latency measurements. File descriptor counts are available on Linux.

### Automated security audit

Run `./pushover_audit.bash` from the repository. It uses Bandit and pip-audit
from the existing picture-frame audit environment (`~/.cache/picture-frame-audit/bin`),
or the directory specified by `PUSHOVER_AUDIT_BIN`. Install Gitleaks separately
(a version supporting `git` and `dir` commands). The script scans production
source, the active Python interpreter's purelib directory, Git history across
local refs, tracked files and non-ignored untracked working-tree files. Gitleaks output is redacted.
Review .gitignore before running: non-ignored private files may be scanned locally.
Ignored untracked files, symlinks, remote-only refs and staged-only content not present in history
or the working tree are not covered. Empty snapshots are rejected. pip-audit requires network access and
scans installed packages, not just this utility's dependencies. A nonzero
exit indicates a finding or audit failure; review results privately.

## Preparing a contribution

Install coverage.py in your development environment if needed (`python3 -m pip install coverage`). No third-party runtime packages are required. For headless testing, run:

```bash
python3 -m coverage run --rcfile=.coveragerc -m unittest discover -s tests -v
python3 -m coverage report --rcfile=.coveragerc --fail-under=100
```

Review `documentation/PUBLIC-FILES-13.txt` before staging files. Keep private credentials, runtime metadata, logs and generated reports out of Git. Run the security audit again after staging and after committing, before publishing.

## Continuous integration

GitHub Actions and GitLab CI run the same headless `pushover_ci.bash` script
on Python 3.13 and 3.14. Tests use fake credentials and block live network
calls. Both pipelines require 100% combined statement and branch coverage
and a clean Bandit scan, and retain HTML and Cobertura XML coverage reports.
Development tools are installed from `requirements-dev.txt`; there are no
third-party runtime dependencies. Run locally with:

```bash
python -m pip install -r requirements-dev.txt
./pushover_ci.bash
```

The full local security audit remains separate from CI. See
[release notes](documentation/RELEASE-13.md) for the v1.0.0 release candidate.

### Reproducible distribution builds

On Linux x86_64 with Python 3.13 or 3.14, run from a clean, trusted checkout:

```bash
bash verify_reproducibility.bash
```

This performs two independent audited packaging builds, verifies their checksum
manifests and requires identical wheel and source distribution bytes. The
packaging scripts use pinned build tools and derive `SOURCE_DATE_EPOCH` from
the Git commit. GitHub and GitLab CI also compare Python 3.13 and 3.14 artifacts
within each service.

Compare existing artifact directories without rebuilding:

```bash
bash verify_reproducibility.bash /path/to/first /path/to/second
```

Before publishing a new release, require green pipelines on both mirrors and
compare their artifacts from the same commit. See
[reproducible builds and release checklist](documentation/REPRODUCIBLE-BUILDS-18.md)
for details and limitations. Previously published release assets are unchanged.

## License

Copyright (c) 2026 David McCall.

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

This is an independent utility and is not an official Pushover product.
