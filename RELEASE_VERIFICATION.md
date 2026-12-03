---
title: Windows Release Verification
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-02
---

# Windows Release Verification

Status: PASS

Release: 2.2.6

Publication status: APPROVED

Candidate source: b07abe372f4b0f04a4abb2a448312d282247233e
- Local installer automation passed: **YES**
- Public-release source archive from clean Git ref: **YES**
- Exact CUDA, DirectML and CPU runtime checks passed: **YES**
- Clean Windows install and upgrades from 2.2.4 and 2.2.5 passed: **YES**
- Manual gate evidence complete: **YES**
- Ready to publish without remaining manual gates: **YES**

The verified package files are the CUDA installer, DirectML portable zip, and matching source archive from the candidate build. The published SHA-256 list identifies the exact bytes.

[Protected source checks](https://github.com/CRSD-Lau/deep-live-cam/pull/125) · [Candidate package checks](https://github.com/CRSD-Lau/deep-live-cam/actions/runs/47000026469) · [Clean Windows checks](https://github.com/CRSD-Lau/deep-live-cam/actions/runs/47007017790) · [Manual gate record](docs/release-evidence/v2.2.6/MANUAL_RELEASE_GATES.md) · [Owner confirmation](docs/release-evidence/v2.2.6/OWNER_MANUAL_CONFIRMATION.md)
