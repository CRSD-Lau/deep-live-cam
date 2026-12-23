#!/usr/bin/env python3
"""Build the project-owned Windows OBS atomic bridge with locked setuptools.

The Windows SDK implements InterlockedExchange as a compiler intrinsic on
x64. Compiling the tiny bridge avoids resolving a nonexistent DLL export.
No binary is downloaded or installed separately by the end user.
"""

from __future__ import annotations

import os
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if sys.platform != "win32":
        raise SystemExit("OBS atomic bridge requires the Windows SDK/MSVC toolchain.")

    from setuptools import Extension, setup

    # Explicit package list avoids automatic discovery in this flat checkout.
    old_cwd = Path.cwd()
    try:
        os.chdir(ROOT)
        with tempfile.TemporaryDirectory(prefix="dlc-obs-atomic-") as build:
            setup(
                name="dlc-obs-atomic",
                version="1.0.0",
                packages=["runtime"],
                ext_modules=[
                    Extension(
                        "runtime._obs_atomic",
                        sources=["runtime/obs_atomic.c"],
                        extra_compile_args=["/O2", "/W4"],
                    )
                ],
                script_args=[
                    "build_ext", "--inplace", "--force",
                    "--build-temp", str(Path(build) / "objects"),
                    "--build-lib", str(Path(build) / "lib"),
                ],
            )
    finally:
        os.chdir(old_cwd)

    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    result = ROOT / "runtime" / f"_obs_atomic{suffix}"
    if not suffix or not result.is_file():
        raise SystemExit("The OBS atomic bridge was not built for the active Python ABI.")

    # Validate the exact built extension in a fresh interpreter. No camera,
    # mapping, OBS installation, model weights or hardware needed for this.
    subprocess.run(
        [
            sys.executable,
            "-c",
            "import ctypes; from runtime import _obs_atomic;"
            " value = ctypes.c_uint32(7);"
            " assert _obs_atomic.exchange_u32(value, 0xffffffff) == 7;"
            " assert value.value == 0xffffffff;"
            " assert _obs_atomic.exchange_u32(value, 3) == 0xffffffff;"
            " assert value.value == 3",
        ],
        cwd=ROOT,
        check=True,
    )
    print(f"Built and verified {result.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
