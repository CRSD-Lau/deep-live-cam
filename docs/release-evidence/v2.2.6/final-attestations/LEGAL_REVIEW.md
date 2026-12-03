---
title: Release Compliance Delta Review
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-02
---

# Release Compliance Delta Review

Status: PASS

Release: 2.2.6

Publication status: APPROVED

Candidate source: b07abe372f4b0f04a4abb2a448312d282247233e
- [x] The candidate build generated separate current CUDA and DirectML dependency inventories.
- [x] The installer and portable runtime contain the versioned Pillow 13.0.0 and setuptools 84.2.1 notices, Qt licence text, and the bundled-binary and model obligations.
- [x] Both runtime payloads contain zero model/checkpoint files. The matching Git-ref source and its archive membership, source manifest, and checksums passed the release validator.
- [x] The candidate retains the previously documented CUDA DLL provenance, AGPL source distribution and native dependency notices.

[Build and package validation](https://github.com/CRSD-Lau/deep-live-cam/actions/runs/47000026469) · [Bundled binary obligations](../../../../LICENSES/BUNDLED_BINARY_OBLIGATIONS.md) · [Third-party notices](../../../../THIRD_PARTY_NOTICES.md)
