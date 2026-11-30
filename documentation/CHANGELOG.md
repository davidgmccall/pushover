# Pushover Python Utility changelog

## 1.0.1 (release candidate)

### Documentation and verification
- Record the shared Pushover integration with picture-frame and Holiday Display, including offline backend integration tests in those applications.
- Add the cross-project regression and security verification runner and release inventory review.
- Record the November 30, 2026 local audit: 37 Python tests, complete statement and branch coverage, no outstanding Bandit or Gitleaks findings, and no known vulnerabilities in the audited Python environment.
- No new Pushover runtime behavior is introduced by the integration and release-documentation updates.

### Verification and release status

Recorded local verification on 2026-11-30 (Python 3.14.4): 37 Python tests passed, 217 statements and 60 branches covered (100%). The audited shared Python environment had no known dependency vulnerabilities. The recorded historical and current-source Gitleaks scans passed with reviewed fingerprint exclusions where applicable. These results describe the tested environment, not a guarantee of security or a new hosted CI run. Planned tag: `v1.0.1`. Final staged-file review, hosted CI and publication remain pending.
