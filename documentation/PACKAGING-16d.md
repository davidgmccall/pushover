# Phase 16d — Build and audit distributions

Run from the Pushover repository after installing Phase 16b and 16c.
Use a separate build virtual environment, not the application interpreter's
site-packages. This script invokes the configured Setuptools PEP 517 hooks
in that environment; it does not perform a further nested isolated build.
Setuptools 82.0.1 was tested. The exact metadata allowlists intentionally fail
closed if a future backend produces a different layout.

```bash
python3 -m venv "$HOME/.cache/pushover-build"
"$HOME/.cache/pushover-build/bin/python" -m pip install 'setuptools==82.0.1'
"$HOME/.cache/pushover-build/bin/python" build-distributions.py
```

Requires the real executable at `~/.local/bin/gitleaks`. It scans the six
allowlisted inputs and the unpacked source distribution, original wheel and
rebuilt wheel. No repository-specific Gitleaks ignore file is copied. Normal
Gitleaks configuration/environment on the host still applies. Builds use a
fresh private temporary snapshot, excluding the actual private configuration,
logs, caches, old build outputs and other repository files. The script rejects
unexpected archive members, checks that the source payload and wheel module
and license match the input bytes, checks wheel metadata and entry point, and
compares all decompressed wheel member contents after rebuilding from sdist.
This is a content comparison, not a byte-for-byte reproducibility guarantee.
The input license must resemble full MIT text; this is not a legal audit.

Only after every check succeeds are the original wheel, sdist and SHA256SUMS
copied into a new `dist/audited-<version>-<random>/` directory. Earlier audited
runs remain unchanged. Verify checksums from the printed directory with
`sha256sum -c SHA256SUMS`. Do not publish development builds.

Validation in the disposable fixture: Python 3.13.5, Setuptools 82.0.1,
reconstructed Phase 16c source, synthetic full MIT license and synthetic
excluded private files. Both real builds and the sdist rebuild passed.
Extra wheel member rejection and scanner failure before output were tested.
Gitleaks was unavailable in the container: scanner invocations and exit
handling were tested using a substitute, not real credential scanning.
Actual local README, license, scanner results and Python 3.14 builds require
verification. No runtime code changed; no notification was sent. Isolated
installation of the audited wheel is planned for Phase 16e.
