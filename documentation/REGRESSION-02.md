# Phase 2 — Storage and baseline tests

Storage is selected at each call using PUSHOVER_STORAGE:
- auto (default): existing ~/Dropbox/Environment/hosts directory, otherwise local.
- local: $XDG_STATE_HOME/pushover or ~/.local/state/pushover.
- shared: set PUSHOVER_METADATA_DIR to an explicit directory.
- disabled: no persistent metadata, duplicate suppression or persistent rate limits.

Directories and missing metadata are initialized automatically. Existing JSON names and schema are retained; no migration is performed. Logs still contain tokens in filenames; this is deferred to the credential-security phase. Shared cloud synchronization is not a distributed locking mechanism. Existing network/error behavior remains pending later phases.

Run ./pushover_test.bash with coverage installed. Tests inject fake secrets, temporary home directories and mocked HTTP connections. No live notifications are sent. Python 3.13.5 was used for validation; Python 3.14 remains to be verified.
