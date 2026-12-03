# Phase 18h — Final regression and security verification

Date: 2026-12-03
Verified development commit: `ccac20baa6ff16b40dd9843c4bd4c6792e5a41a8`.
Local interpreter: Python 3.14.4 on Linux.

## Regression

- 43 tests passed.
- 263 production statements and 74 branches: 100% coverage, no missing statements or partial branches.
- GitHub Actions and GitLab CI: successful, with Python 3.13 and 3.14 packaging and reproducibility gates (GitLab confirmed by maintainer).

## Security and performance

- Bandit: no findings in the scanned scope.
- Gitleaks: no findings in scanned working-tree snapshot, history or distributions.
- pip check: no broken requirements.
- pip-audit: no known vulnerabilities in audited packages.
- The two unpublished local distributions, dgm-pushover and dgm-source-monitor, were skipped by PyPI-based vulnerability lookup; this is not a vulnerability assessment of their source.
- Offline benchmark: unique local 667.4 calls/s; duplicate local 744.7 calls/s; disabled storage 1112.9 calls/s. File descriptors remained 6 to 6.

## Reproducibility

Two independent local packaging builds passed the permanent verifier, including SHA-256 manifest validation and byte-for-byte wheel and source archive comparisons. Both CI services enforce independent repeat builds and cross-Python-version comparisons. Cross-host comparison remains a separate operation.

## Repository verification

The main branch matched on GitHub and GitLab at the verified development commit. All published annotated release tag objects and peeled commits matched between mirrors.
Pushover release v1.1.0 remains unchanged (tag object 5eb57a93d7e22b51c2e95c051d96fd5a7b829f94; commit e6696c496234ff406dfc3c00e55b8ad83a333630).

## Conclusion

Phase 18 technical acceptance checks passed on the verified development revision. No application source, runtime dependencies, package versions or published release assets are changed by this report. This documentation commit changes the Git timestamp used for subsequent builds, so its artifacts will have new checksums. Synchronize the report commit to both mirrors and require green CI before closing the phase.

See [REPRODUCIBLE-BUILDS-18.md](REPRODUCIBLE-BUILDS-18.md) for the ongoing release checklist and reproducibility limits.
