# Phase 17f — Final regression and security verification

Date: 2026-12-03

## Results

The maintainer reported that the final local regression, 100% coverage,
packaging and security commands completed successfully, including the
Source Monitor audit after correcting the artifact-directory selection
command. The two permanent public Git installation scripts each reported
four passing tests and no failures. The earlier combined verification
also reported eight passing tests on Python 3.14.4.

| Check | Result |
| --- | --- |
| Public GitHub and GitLab default-branch installation | PASS |
| Public GitHub and GitLab tagged-release installation | PASS |
| Permanent credential-isolated verification script | PASS (maintainer reported) |
| Local regression and coverage checks | PASS (maintainer reported) |
| Local packaging and security audit | PASS (maintainer reported) |
| GitHub Actions on verified HEAD | Success |
| GitHub/GitLab HEAD and release tag comparison | Identical |
| GitLab CI | Not independently confirmed |

## Verified Git references

Both public mirrors reported identical references before this
documentation commit:

- HEAD: `49cc4508fc9306343810c2e3fff70d59001a2fb5`
- Annotated tag v1.1.0: `5eb57a93d7e22b51c2e95c051d96fd5a7b829f94`
- Dereferenced tag commit: `e6696c496234ff406dfc3c00e55b8ad83a333630`

The v1.0.0 and v1.0.1 tag objects and their dereferenced commits also matched on both mirrors.

The earlier Phase 17 installation record lists the ref identifiers printed
by pip. The explicit SSH ref comparison above distinguishes annotated
tag objects from the commits they reference.

## Closure

No application code changes, version bump or release retagging are
required. The local acceptance checks and public installation verification
are complete. The final documentation commit must be synchronized to
GitLab, and the resulting CI status should be checked on both hosts.
The local audit results are maintainer-reported; raw complete audit logs
were not independently inspected for this record.

See [Phase 17 installation verification](GIT-INSTALL-17.md) for the
repeatable installation procedure.
