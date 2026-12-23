# Bundled Binary License Obligations

This notice summarizes high-attention obligations for native libraries and copyleft dependencies bundled in the Windows PyInstaller payload. It is not legal advice. Re-check package metadata and upstream notices before each public release candidate.

## Why this file exists

The Windows installer ships a Python runtime, Python packages, native extension modules, and third-party DLLs. Some components are permissively licensed, while others carry LGPL/GPL-family obligations that need more care than a package-name table.

Keep this file installed beside `THIRD_PARTY_NOTICES.md`, `COMPLIANCE.md`, and `LICENSES/PYTHON_DEPENDENCIES.md`.

## High-attention bundled components

| Component | Local metadata observed | Release handling |
| --- | --- | --- |
| `PySide6`, `PySide6_Addons`, `PySide6_Essentials`, `shiboken6` | `LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only` | Preserve Qt for Python license files and notices. Keep the installed `_internal/PySide6`, `_internal/shiboken6`, and plugin DLL layout inspectable. Do not prohibit reverse engineering for debugging LGPL-covered components. Choose and document the applicable LGPLv3 or compatible GPLv3 option. For LGPLv3, preserve full license text and notices, exact Corresponding Source under publisher-controlled access, and a documented/tested modified-library replacement/relink route. See [Qt licensing FAQ](https://www.qt.io/faq/qt-open-source-licensing). |
| `easydict` | `LGPL-3.0` | Include LGPL notice and corresponding source availability. The AGPL corresponding-source release should include the exact dependency versions used to build the binary. |
| `cv2_enumerate_cameras` | GPL license text in package metadata | Include GPL notice and corresponding source availability. Version 1.1.15 is [GPLv3](https://pypi.org/project/cv2-enumerate-cameras/1.1.15/); use GPLv3/AGPLv3 section 13 for combination, and provide exact corresponding dependency source, not merely a version pin. Later releases advertise MIT; evaluate separately, do not retroactively relicense 1.1.15. |
| OBS-derived writer (`runtime/obs_queue.py`) | GPL-2.0-or-later, GPLv3 elected for AGPLv3 combination | Preserve the project-owned AGPL atomic bridge source/build script and [OBS grant/attribution and modification history](OBS_QUEUE_PROVENANCE.md), full [GPLv3 text](GPL-3.0.txt), and exact corresponding source. Reject pyvirtualcam and any old native extensions in new bundles. |
| ONNX Runtime GPU or ONNX Runtime DirectML, TensorFlow, OpenCV, NumPy/SciPy, Pillow, PySide6 | Native DLLs and `.pyd` extension modules | Preserve bundled notice/license files collected from the selected runtime wheel. Review native-library notices in the generated `WINDOWS_BUNDLE_MANIFEST.md` and installed `_internal` tree before publishing. CUDA and DirectML are separate, mutually exclusive build profiles. |
| NVIDIA CUDA/cuDNN runtime DLLs from pinned `torch==2.11.0+cu128` | CUDA 12/cuDNN 9 DLLs copied into the PyInstaller `_internal` payload for ONNX Runtime GPU loading | Keep exact DLL names, hashes, versions, vendor redistributable-list evidence and conditions. Ship the wheel's notices plus applicable NVIDIA terms; the PyTorch license is not NVIDIA redistribution permission. |
| Inno Setup | Build-time installer tool, not part of the installed runtime payload | JR Software currently asks commercial users to buy a commercial license even though the installer compiler is used only as a build tool here. Confirm publisher acceptance before commercial production distribution. Source checked on 2026-05-19: https://jrsoftware.org/isorder.php |

## Native redistribution review, 2026-12-23

- The actual public v2.2.6 DirectML ZIP was inspected by HTTP byte range. The `_internal/onnxruntime/capi/DirectML.dll` PE version is **1.15.4.0**, SHA-256 `0489a854150b171c9eb6495c38c7e6363c9528151b9cdae066cfe770a18fd5b4`, matching the version pinned in [ONNX Runtime v1.23.0 build configuration](https://github.com/microsoft/onnxruntime/blob/v1.23.0/cmake/external/dml.cmake). The ZIP includes the ORT MIT license but no separately named DirectML redistribution license or ORT ThirdPartyNotices.txt. The [DirectML 1.15.4 license](https://www.nuget.org/packages/Microsoft.AI.DirectML/1.15.4/License) is separate and conditions redistribution as part of qualifying Windows/Xbox apps. Confirm its relevance to this exact DLL and preserve required notices before publication. Do not assert ORT's MIT grant covers it.
- Qt/PySide/shiboken notice directories in that ZIP have metadata and commercial-reference text. Other GPL/LGPL texts may be present elsewhere; no tested replacement/relink procedure or publisher-controlled exact Qt/PySide source has been demonstrated by this audit. Obtain exact [Qt 6.11.1 module source](https://download.qt.io/archive/qt/6.11/6.11.1/submodules/) and [PySide/Shiboken 6.11.1 source](https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.11.1-src/) and retain the relevant complete corresponding source/build information. A link alone does not fulfill all distributor obligations.
- Review exact CUDA/cuDNN runtime files, including cuSOLVER Mg, nvJitLink and zlibwapi, against [CUDA 12.8.2 EULA](https://docs.nvidia.com/cuda/archive/12.8.2/eula/index.html) and the matching cuDNN version/license (e.g. [cuDNN 9.19.0 EULA](https://docs.nvidia.com/deeplearning/cudnn/backend/v9.19.0/reference/eula.html) for previously inspected files). Vendor designations and conditions constrain redistribution, including the proprietary-library boundary when combining with copyleft. Confirm exact eligible DLLs and whether the applicable terms and AGPL obligations can both be met; seek qualified review if uncertain. Original CUDA installer payload was not independently extracted for this review.
- Record current exact package-specific license files and ORT third-party notices for both profiles, and regenerate inventories from the exact candidates rather than reusing historical manifests. A previous internal release signoff is not a rightsholder grant or independent legal opinion.

## Release checklist

- Include `LICENSE`, `THIRD_PARTY_NOTICES.md`, `COMPLIANCE.md`, `LICENSES/PYTHON_DEPENDENCIES.md`, `LICENSES/THIRD_PARTY_LICENSES/`, `LICENSES/WINDOWS_BUNDLE_MANIFEST.md`, `LICENSES/OBS_QUEUE_PROVENANCE.md`, `LICENSES/GPL-3.0.txt`, and this file in the installer.
- Publish complete corresponding source for the exact binary release, including packaging scripts and modifications.
- Keep the PyInstaller `onedir` layout for release builds unless legal review approves a different layout. The directory layout makes DLLs and package metadata easier to inspect than a single-file executable.
- Do not strip third-party `.dist-info`, `licenses`, or native notice files merely to reduce package size.
- Document and test the chosen LGPL replacement/relink route, provide proper corresponding source or a valid offer where permitted, and satisfy notices and reverse-engineering rights; or obtain qualified review of an alternate legal grant.
- Re-run `tools/generate_python_dependency_licenses.py` and `tools/generate_windows_bundle_manifest.py` for every release candidate.
- Re-run `tools/collect_third_party_license_files.py` for every release candidate so high-attention package license files from the build environment are copied into `LICENSES/THIRD_PARTY_LICENSES/`.

## Not bundled

The Windows installer intentionally does not bundle model/checkpoint files, ffmpeg/ffprobe, OBS, GPU drivers, the CUDA Toolkit installer, or TensorRT system runtime installers. The CUDA profile bundles selected CUDA/cuDNN runtime DLLs from the CUDA-enabled PyTorch wheel so `onnxruntime-gpu` can load in the frozen app. The DirectML portable profile instead bundles `onnxruntime-directml` and `DirectML.dll`; it does not bundle CUDA runtime DLLs. Re-run legal review for both profiles before promoting DirectML to a public release asset.
