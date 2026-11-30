# Phase 16b — Declarative packaging metadata

Baseline: published v1.0.1; new development distribution version 1.1.0.dev0. The distribution name is dgm-pushover (PyPI availability not checked); the module and console command remain pushover. Setuptools >=77 is required for SPDX license metadata. The Python requirement is >=3.13, with Linux as the initially tested platform. No runtime dependency is declared. This phase changes no runtime source, tests, CI or credentials.

`pyproject.toml` explicitly selects the single module and registers `pushover:main`. `MANIFEST.in` clears the initial file list and selects only the runtime module, build metadata, README, LICENSE and existing environment-variable-only configuration example. Setuptools adds generated metadata. The wheel excludes the configuration example as well as tests, documentation, local scripts, private configuration and state. Build from clean source, not a reused build directory; manifest rules do not protect against arbitrary stale build products or secrets inserted into allowed files.

## Verification

Reconstructed source from supplied incremental archives, Python 3.13.5, setuptools 82.0.1. 37 regression tests passed, 217 statements and 60 branches, 100% coverage. Mocked network only. Built sdist and wheel using the existing backend without isolation and rebuilt a wheel from the sdist. Exact file allowlists and metadata/entry-point checks passed. Synthetic local secrets, .env, logs and state files were excluded. Actual LICENSE and final local README were not supplied; a placeholder LICENSE was used exclusively in the disposable build fixture. No fixture distribution is shipped. Gitleaks was unavailable; credential scanning and actual clean-checkout builds are deferred to 16d. Verify actual LICENSE and README prior to building a publishable distribution.

The eager `pushover_secrets` import is unchanged. Do not remove the existing .pth or install this as a replacement for a working runtime yet. Phase 16c will handle deferred credentials; later phases will verify installed execution outside the checkout, scan distribution contents, and update CI. No PyPI publication or Git tag is performed.
