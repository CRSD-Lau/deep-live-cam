---
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-07
---

# Windows Release Checklist

The published 2.2.6 checks are recorded in the [2.2.6 release evidence](docs/release-evidence/v2.2.6/README.md). Use this template for a new candidate build.

Release: `2.2.7`

Status: PENDING

Publication status: NOT APPROVED

This is the 2.2.7 security release candidate. The [archived 2.2.4 receipt](docs/release-evidence/v2.2.4/final-attestations/RELEASE_CHECKLIST.md) applies only to its original artifacts.

- [ ] Complete source CI, CodeQL, dependency lock reproducibility, and security audits.
- [ ] Build both Windows profiles and corresponding source from the same immutable commit.
- [ ] Verify installer, portable archive, source hashes, dependency inventories, and licence notices.
- [ ] Validate exact candidate CUDA/DirectML provider and processing behavior on supported hardware.
- [ ] Complete fresh clean-Windows installation/upgrade and OBS receiver checks.
- [ ] Complete all active manual gate documents and strict publish-readiness verification.
- [ ] Obtain publication authorization for the verified candidate before tagging or publishing.

The published v2.2.6 release is the primary upgrade baseline. Also verify an upgrade from v2.2.5. Preserve current user data and a verified backup before any separately authorized upgrade. Use the Windows Release Candidate Build workflow with `app_version=2.2.7` and `git_ref=<immutable source SHA>`.
