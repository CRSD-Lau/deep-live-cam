---
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-07
---

# Release Compliance Delta Review

Status: PENDING

Release: `2.2.7`

Publication status: NOT APPROVED

Candidate source: pending immutable candidate commit and build artifacts.

The archived [2.2.4 attestation](docs/release-evidence/v2.2.4/final-attestations/LEGAL_REVIEW.md) applies only to its original binaries. Complete these checks against the new 2.2.7 artifacts and record exact hashes, source commit, hardware, and evidence before publication.

- [ ] Generate fresh CUDA and DirectML Python dependency inventories from their clean packaged environments.
- [ ] Verify Pillow 13.0.0 and setuptools 84.2.1 metadata and licence notices in both final artifacts.
- [ ] Inspect Qt texts, CUDA provenance, source attribution, model exclusions, and exact corresponding source.

## Blocking review items from issue #134 (2026-12-23)

- [ ] Confirm the file provenance and GPLv3 election for the OBS-derived writer in [OBS queue provenance](LICENSES/OBS_QUEUE_PROVENANCE.md), including exact packaged source and notices, and corresponding source/build instructions for the project-owned compiled Windows atomic bridge. Do not mark PASS solely because the old package has been removed from a lock.
- [ ] Produce fresh CUDA and DirectML artifacts and verify both GUI/CLI archives and external runtime trees exclude all legacy pyvirtualcam code and model/cache weights; record exact hashes and preserve rollback. Confirm real OBS receiver and hardware verification separately.
- [ ] Provide exact corresponding source and notices for copyleft dependencies, complete Qt/PySide/Shiboken source availability, chosen legal option and tested LGPL replacement/relink route where applicable.
- [ ] Verify vendor redistribution grants and full native notices for the exact CUDA/cuDNN and DirectML runtimes, including their proprietary-library boundaries. The DirectML 1.15.4 and ORT third-party notices require attention in the previous artifact. See [binary obligations](LICENSES/BUNDLED_BINARY_OBLIGATIONS.md).
- [ ] Recheck InsightFace, GPEN and dependency-managed model rights; confirm all model/checkpoint exclusions and documented limitations for intended use/distribution.
- [ ] Record qualified review of unresolved legal questions and obtain owner approval before any new public binary or change to prior release availability. Existing verified source links/immutable evidence remain intact.

The status remains PENDING until these are satisfied against an exact release candidate; this is an engineering review, not a legal assurance.
