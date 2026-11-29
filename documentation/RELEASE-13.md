# v1.0.0 release candidate — Phase 13

## Release highlights

- Standalone Python notification utility with no third-party runtime dependencies.
- Optional Dropbox storage, local state and disabled persistence modes.
- HTTPS timeouts, response validation and resource cleanup.
- Atomic metadata updates, local file locking and private file permissions.
- Duplicate suppression and period-based counters.
- Offline regression tests and benchmarks, with GitHub and GitLab CI.
- Local Bandit, pip-audit and Gitleaks audit workflow.

## Validation

Python 3.13.5: 37 tests passed; 217 statements and 60 branches covered (100%). HTML and XML coverage generated. Bash scripts checked individually for syntax. Offline benchmark (100 iterations per case): 100 unique, 1 duplicate and 100 disabled-storage mocked requests; file descriptors remained 6 to 6 in each case.

The user previously reported clean Bandit, pip-audit and Gitleaks working-tree results in Phase 10b. Repeat these scans on the final candidate. Git history scanning reported three scanned commits versus four reachable commits; the discrepancy remains unverified. Hosted CI, current remote destinations, LICENSE contents and Python 3.14 regression results require local confirmation. No release or tag has been published by this phase.

## Release gate

Review the public inventory, run regression and security checks, stage only approved files, review the staged diff privately, commit, audit again, and push to confirmed destinations. Wait for both Python versions on both CI services to pass before creating the annotated v1.0.0 tag and publishing releases. Do not publish credentials or generated state.
