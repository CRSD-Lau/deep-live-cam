---
title: Clean Windows Verification
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-02
---

# Clean Windows Verification

Status: PASS

Release: 2.2.6

Publication status: APPROVED

Candidate source: b07abe372f4b0f04a4abb2a448312d282247233e
- [x] Fresh install and uninstall passed for the exact CUDA installer with its SHA-256 verified.
- [x] Both public baselines, 2.2.4 and 2.2.5, upgraded on disposable Windows Server 2022 runners. The installed executable matched the fresh candidate and the settings and model files survived upgrade and uninstall.
- [x] The release owner confirmed interactive clean Windows acceptance and shortcut launch for the exact 2.2.6 builds.
- [x] The hosted installer verified per-user registration, consent cancellation, CPU startup, and model exclusion.

[Exact hosted Windows tests](https://github.com/CRSD-Lau/deep-live-cam/actions/runs/47007017790) · [Owner confirmation](docs/release-evidence/v2.2.6/OWNER_MANUAL_CONFIRMATION.md)
