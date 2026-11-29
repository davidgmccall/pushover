# Phase 7 — Credential security

New state and log filenames use a sanitized alias and 96-bit SHA-256 token digest. Legacy JSON is renamed under the new lock when no new state exists. Stop old versions before migration; cloud synchronization is not distributed locking. Old logs and locks are intentionally retained. Active files are private (0600), new leaf directories request 0700. Existing directories are unchanged. CLI help uses an alias. Metadata errors and HTTP reason text no longer expose arbitrary exception or server text. Message contents remain logged. Example secrets configuration uses environment variables; existing aliases and API defaults are retained.

Validation: Python 3.13.5, 32 tests, 224 statements and 70 branches, 100% coverage. Mocked HTTP and socket guards. Python 3.14 and real shared storage not tested here.
