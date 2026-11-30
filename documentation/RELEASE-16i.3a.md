# Phase 16i.3a — Selective release staging

The release candidate is Pushover 1.1.0. The local release regression passed all
1,304 tests with 100% measured Python and JavaScript coverage. The final source,
history, dependency and distribution audit passed before this staging utility
was added. Existing targeted Bandit annotations remain in effect.

Run `python3 documentation/stage-release-16i.3a.py` to preview the exact
allowlist from the audited working-tree inventories. Review the files and run
again with `--stage` to stage only those paths. Unexpected tracked changes,
untracked visible files, ignored expected files, and conflicts stop the utility.
The obsolete untracked Pushover README patch is explicitly excluded and left
untouched. Other historical migration utilities and phase documentation remain.

The tested release assets are in `dist/ci-packaging-2oi3Rhzb`. The utility checks
their recorded SHA-256 values, the checksum manifest, six source archive inputs,
and the wheel's module and license against the working tree and staged blobs.
It scans the exact index contents (no checkout filters) with Gitleaks using an
empty historical fingerprint ignore file, and Bandit using the existing test
and benchmark exclusions. It prints the verified index tree IDs. If any check
fails after staging, the selected files remain staged for review; nothing is
committed or pushed. No credentials or generated archives are added. Do not
change staged content after verification without repeating the checks.

Hosted CI, commits, tags and release publication are separate later steps.
The private Python credential file is trusted executable configuration and
must remain outside Git.
