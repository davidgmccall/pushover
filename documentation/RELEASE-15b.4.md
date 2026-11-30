# Release staging and exact-index credential review — Phase 15b.4

Candidates: Pushover `v1.0.1`, picture-frame `v1.0.2`, Holiday Display `1.0.5`.
The explicit allowlists are derived from the Phase 15b.1 inventory plus the Phase 15b.2–15b.4 documentation and release metadata. The phase scripts are included for reproducibility; no private configuration is intentionally staged.

Run `python3 documentation/stage-release-15b.4.py --stage` from Pushover. Without `--stage`, only preflight checks run. All three repositories must pass preflight first. The script rejects unknown changed/untracked files, ignored required files, partially staged files, non-main branches and unexpected candidate metadata. It stages named paths only, then materializes every raw Git blob in the proposed index tree into a private temporary directory and runs redacted Gitleaks. Symlink contents are scanned as bytes, never followed; unsupported tree entries fail. The printed tree IDs identify the scanned contents. Normal exit removes the temporary copies. No history is rewritten, committed, tagged or pushed. On failure, any completed staging remains for inspection. Do not run concurrent Git writers.

Review the staged diffs locally (do not paste unredacted credentials from removed historical lines). Rerun the combined verification including updated metadata and scripts, confirm production startup, check remote tags before committing/publishing, and rerun the staged scan after any staging change. Gitleaks results are not a guarantee of absence of all credentials.
