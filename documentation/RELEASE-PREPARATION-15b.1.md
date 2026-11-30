# Phase 15b.1 — Release preparation

Read-only local inventory of expected integration and security update paths, derived from supplied incremental archives. It checks existence, tracked/untracked/ignored status, Git working tree status, local tags, and whitespace. It does not verify file contents against archives, require a clean working tree, or approve publication. Untracked paths are normal before staging; ignored expected paths require review. No automatic force-add, staging, commits, tags, pushes or history rewriting.

Run `./documentation/review-release-15b.1.bash` from the Pushover checkout. Paths may be overridden with PUSHOVER_REPO, FRAME_REPO and HOLIDAY_REPO.

Before committing, confirm the Phase 15a.14 combined verification passes locally; check actual picture-frame startup after 15a.12a, web navigation, restart and weather display; review unexpected changed paths, private configuration and the historical fingerprint exclusions. Both old application tokens were reported revoked by the repository owner. No additional exclusions are introduced here.

Do not select release versions until existing local and remote tags are reviewed. Update README badges and release notes after final test counts are confirmed. The inventory helper is a review aid; decide whether to include it and the combined verification helper in the public release.
