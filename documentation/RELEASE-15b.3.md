# Phase 15b.3 — Pushover Python Utility release preparation

- Previous local tag reported by the user: `v1.0.0`.
- Selected release candidate: `v1.0.1` (not yet published).
- Version selection is based on the local tags and supplied source snapshots; remote tags and hosted releases must be checked before publication.
- The recorded 2026-11-30 verification remains in `documentation/CHANGELOG.md` and the README. Final staged-file review, CI and manual startup verification remain pending.

Patch release for integration verification and documentation; no Pushover runtime behavior changes.

Run `python3 documentation/prepare-release-15b.3.py` from the repository root after Phase 15b.2. No tags, commits or pushes are created. Change the pending release date/status and remove the README candidate label only during final publication preparation.
