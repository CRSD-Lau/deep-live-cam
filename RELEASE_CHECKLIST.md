---
title: Windows Release Checklist
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-02
---

# Windows Release Checklist

Status: PASS

Release: 2.2.6

Publication status: APPROVED

Candidate source: b07abe372f4b0f04a4abb2a448312d282247233e
- [x] Protected source checks and CodeQL passed.
- [x] Both Windows profiles and corresponding source came from the exact Git commit.
- [x] Installer, portable and source hashes matched, and current inventories and notices passed.
- [x] Both strict hardware provider checks passed. The owner confirmed processing and OBS against the exact profiles.
- [x] Clean installation, upgrade from both public baselines, and data preservation passed. The owner confirmed interactive acceptance.
- [x] The release owner explicitly approved publishing the tested 2.2.6 files and corresponding source.

[Manual gate record](docs/release-evidence/v2.2.6/MANUAL_RELEASE_GATES.md) · [Final release verification](RELEASE_VERIFICATION.md) · [Owner confirmation](docs/release-evidence/v2.2.6/OWNER_MANUAL_CONFIRMATION.md)
