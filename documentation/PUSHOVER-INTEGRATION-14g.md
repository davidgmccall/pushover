# Phase 14g — Cross-project compatibility

Revalidated the reconstructed Phase 13 Pushover, Phase 14c picture-frame and Phase 14f holiday_display trees using Python 3.13.5 and Xvfb. Both application suites used PUSHOVER_TEST_SOURCE pointing at the same Pushover source.

| Project | Tests passed | Statements | Branches | Coverage |
|---|---:|---:|---:|---:|
| Pushover | 37 | 217 | 60 | 100% |
| Picture-frame | 372 | 3184 | 868 | 100% |
| Holiday_display | 854 | 5622 | 1712 | 100% |
| Total | 1263 | 9023 | 2640 | 100% |

All three commands exited successfully. Each suite ran separately; simultaneous application operation against shared production state was not tested.

## Contract review

Both wrappers load the backend lazily, suppress ordinary exceptions and SystemExit, and preserve KeyboardInterrupt. Picture-frame defaults duplicate-triggered exits to false while preserving explicit caller overrides; holiday_display always disables them and requires an application token. Holiday_display reads PUSHOVER_APP_TOKEN; picture-frame can use backend defaults. Both integration suites are opt-in and isolate metadata and simulated network responses. No production changes are required by this review.

## Before publishing

Run the local Python 3.14 suites with PUSHOVER_TEST_SOURCE set to the shared checkout. Review git status and git diff --check in each repository. Run local security audits including Git history secret scanning; rotate the previously embedded holiday_display token if valid. Do not commit private credentials, metadata or local launchers. Stage reviewed files, commit, push and verify hosted CI before tagging releases.

## Limitations

No fresh Bandit, pip-audit or Git history secret scan was performed in this phase. Reconstructed trees are not the user's live Git repositories. JavaScript, physical hardware, live API delivery and hosted CI were not tested in this phase. The tests simulate notifications; successful offline tests do not establish live delivery. The .pth registration is interpreter-specific. Dropbox synchronization does not provide distributed locking across hosts.
