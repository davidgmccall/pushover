# Phase 16h.2b — Build dependency remediation

The November 30, 2026 local build-environment pip-audit reported affected versions pip 25.1.1 and setuptools 82.0.1. The highest listed fix versions were pip 26.2.0 and setuptools 84.1.0. Raise the PEP 517 setuptools build minimum to 84.1.0. Keep runtime dependencies empty and the development version unchanged. Upgrade the isolated build environment to at least these reported versions, and audit again before rebuilding. Availability and vulnerability status must be confirmed locally; the minimum is not a guarantee against subsequent findings.

Use a new wheelhouse for the audited build dependency, rebuild both distributions, and rerun isolated installation tests on the new artifacts. Old artifacts are retained for reference, not release. Production Python is not upgraded by these instructions. The unpublished dgm-pushover package is not covered by the PyPI dependency database; its source and distribution audits are separate checks.

The isolated installation verifier now upgrades the pip seeded by ensurepip offline from the wheelhouse before installing the audited artifact. Supply both the audited pip wheel and the audited setuptools wheel.
