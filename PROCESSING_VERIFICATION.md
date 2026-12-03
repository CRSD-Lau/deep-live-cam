---
title: Processing Verification
author: Neil Mitchell
creator: Neil Mitchell
last_modified_by: Neil Mitchell
modifier: Neil Mitchell
date: 2026-12-02
---

# Processing Verification

Status: PASS

Release: 2.2.6

Publication status: APPROVED

Candidate source: b07abe372f4b0f04a4abb2a448312d282247233e
- [x] The exact installer payload passed strict CUDA provider activation and an image render on the GeForce RTX 4070. The test search path excluded an external CUDA Toolkit and included the documented FFmpeg and FFprobe prerequisite.
- [x] The exact DirectML portable ZIP passed strict provider activation on AMD Radeon Graphics. The owner confirmed Preview and Render on the CUDA and DirectML candidates.
- [x] The exact DirectML portable package rendered an image through the CPU provider and wrote a Unicode-named output. The test verified unchanged output dimensions and modified pixels.
- [x] The protected Windows source checks cover enhancement dispatch, audio output, and failed-export preservation. The owner reported Live Output success into OBS.

[Source checks](https://github.com/CRSD-Lau/deep-live-cam/pull/125) · [Owner confirmation](docs/release-evidence/v2.2.6/OWNER_MANUAL_CONFIRMATION.md) · [Exact installer tests](https://github.com/CRSD-Lau/deep-live-cam/actions/runs/47007017790)
