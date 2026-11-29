# Phase 4 — Network reliability

- Set a 15-second socket timeout and close both HTTPS connection and response on all paths after acquisition.
- Require HTTP 200 and JSON object with status 1 before incrementing counters or recording the last sent message.
- Log failure type without response body or exception text; retain exit code 213. No automatic retries.
- Preserve storage modes, metadata format and public interface.
- Add tests for HTTP/API rejection, malformed JSON, timeouts, read failures and cleanup. Network guards remain active.

Validation: Python 3.13.5, 24 tests passed, 176 statements and 64 branches, 100% combined coverage. Python 3.14 and live API not tested. Timeout is per socket operation, not a total deadline. API acceptance does not guarantee device delivery. Ambiguous failures can still result in duplicate delivery if the caller retries. Metadata concurrency and credential-bearing filenames remain for later phases.
