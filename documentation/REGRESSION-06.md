# Phase 6 — Metadata integrity and concurrency

- Serialize each persistent read/send/write transaction with a stable sidecar flock; release on normal return, exception or SystemExit.
- Write metadata through a private temporary file, flush/fsync and atomic replacement; remove temporary files on handled failures.
- Disabled storage does not acquire locks. Existing JSON schema and paths are unchanged.
- POSIX/Linux required. Cloud synchronization does not provide distributed locking. Directory entries are not fsynced; power-loss durability is not guaranteed. API acceptance and local persistence cannot be made one atomic transaction.
- Tests: concurrent threads, simulated fsync/replace failures and existing regressions. 29 passing, 201 statements and 66 branches, 100% coverage. Network mocked and socket guards retained.
