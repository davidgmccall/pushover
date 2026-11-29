# Phase 10a — Automated security audit

Added an opt-in audit runner using Bandit, pip-audit and Gitleaks. Reuses the
picture-frame audit environment by default; no runtime dependencies added.
The runner highlights commands and disables pagers. No production code changed.

Validation: Bash syntax passed; 37 regression tests passed on Python 3.13.5;
217 statements and 60 branches, 100% coverage. The three audit executables
were unavailable in the validation environment, so actual scan results are
pending. Git history was not supplied. The audit is separate from the regular
test runner to avoid requiring network access or extra tools for routine tests.
