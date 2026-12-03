---
title: Model Download Verification
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-02
---

# Model Download Verification

Status: PASS

Release: 2.2.6

Publication status: APPROVED

Candidate source: b07abe372f4b0f04a4abb2a448312d282247233e
- [x] The exact packaged CLI printed the model sources, licence notes, and all five pinned SHA-256 values on an empty model directory.
- [x] Noninteractive cancellation installed zero models. The hosted clean installer repeated the cancellation check.
- [x] All five previously downloaded model files matched the current pinned hashes. The verified model cache was used for the successful CPU and CUDA test renders.

[Hosted consent and missing-model checks](https://github.com/CRSD-Lau/deep-live-cam/actions/runs/47007017790) · [Model distribution audit](../../../../LICENSES/MODEL_LICENSE_AUDIT.md)
