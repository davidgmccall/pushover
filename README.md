# Pushover Python Utility

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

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

Clone this repository or copy `pushover.py` into a directory on your Python module search path. Use Python 3.

The module requires a private `pushover_secrets.py` file and writable log and metadata directories. Create these directories:

```bash
mkdir -p "$HOME/.logs" "$HOME/Dropbox/Environment/hosts"
```

## Credential configuration

Create `pushover_secrets.py` alongside `pushover.py` or elsewhere on `PYTHONPATH`. The following is an example using environment variables instead of hardcoded credentials:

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

Both `framepi` and `dropbox` aliases must exist for the current defaults to work. Additional applications can be registered in both mappings. `NAME_TOKENS` maps names to tokens; `APP_TOKENS` maps tokens to names.

The environment variable names above are an example configuration, not variables read directly by `pushover.py`. Obtain your user key and application tokens from your Pushover account and configure them privately.

### Initialize message metadata

Each registered application needs an existing, readable JSON metadata file. The module does not automatically create a missing file on first use. Run this once from the repository directory after configuring credentials:

```bash
python3 - <<'PY'
from pathlib import Path
from pushover_secrets import APP_TOKENS

base = Path.home() / "Dropbox" / "Environment" / "hosts"
base.mkdir(parents=True, exist_ok=True)
for token, name in APP_TOKENS.items():
    path = base / f"push_over_{token}_{name}.json"
    if not path.exists():
        path.write_text("{}\n", encoding="utf-8")
        path.chmod(0o600)
PY
```

Do not overwrite existing metadata files, as this would discard counters.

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
| `--token` | Registered application alias or token | `dropbox` token |
| `--title` | Notification title | Local hostname |

Prefer aliases rather than raw tokens on the command line. The current help formatter may display the default application token; avoid publishing unredacted help output.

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
| `app_token` | Registered token or alias | `framepi` token |
| `user_key` | Pushover recipient key | `USER_KEY` |
| `title` | Notification title | Hostname |
| `exit_too_many_duplicates` | Exit on reaching the duplicate threshold | `True` |

The function sends synchronously and does not return a delivery result. It logs the HTTP response status and reason. A non-success HTTP status is not explicitly converted into an exception.

Messages longer than 1,024 characters and titles longer than 246 characters are shortened by retaining their beginning and end with an ellipsis marker.

### Holiday Display integration

Holiday Display can import this module to send startup and seasonal notifications. Ensure this repository and the private configuration module are available on its Python search path. For example, from this repository directory:

```bash
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
```

Holiday Display also supports disabling notifications with `--no-pushover`.

## Message limits and duplicate suppression

| Setting | Value |
| --- | --- |
| `HOUR_MAX` | 13 |
| `MONTH_MAX` | 10,000 |
| Duplicate exit threshold | 10 |

These are local application limits, not a statement of the Pushover service quota.

The utility compares the message text with the last recorded message; titles are not part of the duplicate comparison. Suppressed messages are also recorded as the last message. The duplicate counter accumulates within the stored month rather than resetting on every successful send. When the threshold is reached and duplicate exits are enabled, the process exits before writing that invocation's updated metadata.

Counters use local clock hour and month keys. A new hour key clears the previous message and removes other hour keys. A new month key resets the metadata. The keys do not include the day or year, so long gaps between invocations can leave stale counters. Counts are incremented before the HTTP request and may include unsuccessful HTTP responses.

## Persistent state and logging

| Purpose | Location |
| --- | --- |
| Message metadata | `~/Dropbox/Environment/hosts/push_over_<token>_<name>.json` |
| Log file | `~/.logs/push_over_<token>_<name>.log` |

Metadata tracks hourly and monthly counts, the last message, duplicate counts and over-limit counts. Dropbox synchronization is optional in the sense that the directory can be local; the path itself is currently fixed. Concurrent writers are not protected by file locking, so shared counters are best-effort rather than a strict distributed rate limiter.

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

The current implementation includes application tokens in log and metadata filenames and logs message contents and titles. Protect those directories and do not publish their listings or logs. Prefer private permissions and rotate any credentials that have been exposed. The current implementation also logs metadata-loading exceptions, which may reveal a token-bearing path.

## Project structure

```text
pushover/
├── pushover.py
├── README.md
├── LICENSE
├── .gitignore             # recommended
└── pushover_secrets.py    # private, not tracked
```

## Development

Check syntax without sending a notification:

```bash
python3 -m py_compile pushover.py
```

For automated testing, mock HTTPS connections and use isolated temporary metadata and log directories to avoid sending real notifications or modifying production counters. No test suite or coverage figures are claimed here.

## License

Copyright (c) 2026 David McCall.

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

This is an independent utility and is not an official Pushover product.
