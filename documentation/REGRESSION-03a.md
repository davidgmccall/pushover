# Phase 3a — Test isolation

Preserve the mocked HTTP module during runpy execution. Block socket connections, datagram sends and DNS resolution in tests. No production changes.

Python 3.13.5: 20 tests passed; 164 statements, 60 branches, 100%% coverage. Python 3.14 requires local validation.
