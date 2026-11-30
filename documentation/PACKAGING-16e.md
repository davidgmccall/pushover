# Phase 16e — Isolated installation verification

Run from the Pushover repository with the production Python interpreter to test
its Python version. Use only the two artifacts from a successful Phase 16d
build; the checksum manifest is an integrity check, not a signature.

```bash
"$HOME/.cache/pushover-build/bin/python" -m pip download \
    --only-binary=:all: --no-deps --dest "$HOME/.cache/pushover-build/wheelhouse" \
    'setuptools==82.0.1'
python3 verify-installations.py dist/audited-1.1.0.dev0-a32amtym \
    --wheelhouse "$HOME/.cache/pushover-build/wheelhouse"
```

The dependency download uses the configured package index. Subsequent package
installs use `--no-index`, `--no-deps`, a fresh temporary HOME and a local
wheelhouse for the source build's isolated build dependencies. There are no
runtime dependencies. Two separate virtual environments are created without
system or user site packages; the existing editable installation and legacy
local-pushover.pth are not used. A temporary guard is installed in each test
venv to block Python socket connection and DNS APIs during runtime probes;
this is not an operating-system network sandbox. Install only trusted audited
artifacts and build dependencies. No actual credentials are loaded. Both
notifications and server responses are simulated, using a fixed timestamp to
avoid crossing a duplicate-suppression period boundary.

Checks: manifest and archive checksums, isolated installed import and package
metadata, both help entry points, missing credential exit 213, external
synthetic config, twelve repeated calls yielding one simulated request, a
second distinct message yielding one more, state count, pip check, uninstall
and absence of module and console script. Temporary test environments and
synthetic state are removed on exit. Production source and credentials are
unchanged. Build dependency wheel cache remains available for later use.

Validation in the container: Python 3.13.5, existing audited fixture archives
from Phase 16d, Setuptools 78.1.1 available in the local wheelhouse. Both
installations passed, including runtime network guard and uninstall checks.
A tampered wheel failed before installation. The user's actual artifacts and
Python 3.14.4 have not been tested here; run the command above locally.
