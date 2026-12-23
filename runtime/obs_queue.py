# SPDX-License-Identifier: GPL-2.0-or-later
# Derived from the OBS Studio Windows shared-memory queue by its contributors.
# Original source: obsproject/obs-studio, commit 45643adb036c3bb40a7e400203499abb4ad7a3dd,
# plugins/win-dshow/shared-memory-queue.c and .h (GPLv2 or any later version).
# Deep Live Cam Studio modifications, 2026-12-23: writer-only Python adaptation,
# exclusive Win32 mapping, bounded layout, explicit publication barriers, and
# OpenCV NV12 conversion. GPLv3 terms are elected for combination with AGPLv3.
# See LICENSES/OBS_QUEUE_PROVENANCE.md and LICENSES/GPL-3.0.txt.
"""Write NV12 frames to the already-registered OBS Windows virtual camera.

The queue is OBS's internal interoperability format, not a stable public API.
No driver, OBS code from pyvirtualcam, or separate camera provider is installed.
"""

from __future__ import annotations

import ctypes
import struct
import sys
import time
from dataclasses import dataclass
from typing import Protocol

import cv2
import numpy as np

OBS_DEVICE = "OBS Virtual Camera"
OBS_MAPPING = "OBSVirtualCamVideo"
OBS_CLSID = r"CLSID\{A3FCE0F5-3493-419F-958A-ABA1250EC20B}"
# OBS 27.2.1 Windows queue ABI: 9 uint32s, 4-byte alignment padding,
# one uint64 interval (100 ns units), 8 reserved uint32s.
_HEADER = struct.Struct("<9I4xQ8I")
_FRAME_HEADER_BYTES = 32
_STARTING, _READY, _STOPPING = 1, 2, 3
_WRITE_INDEX_OFFSET, _READ_INDEX_OFFSET, _STATE_OFFSET = 0, 4, 8
_UINT32_MAX = 0xFFFFFFFF


def _align32(size: int) -> int:
    return (size + 31) & ~31


@dataclass(frozen=True)
class QueueLayout:
    width: int
    height: int
    fps: int

    def __post_init__(self) -> None:
        if (
            self.width <= 0
            or self.height <= 0
            or self.width % 2
            or self.height % 2
            or not 0 < self.fps <= 10_000_000
        ):
            raise ValueError("OBS output requires positive even dimensions and a positive FPS")
        if self.size > _UINT32_MAX:
            raise ValueError("OBS output dimensions exceed the Windows queue size limit")

    @property
    def frame_bytes(self) -> int:
        return self.width * self.height * 3 // 2

    @property
    def offsets(self) -> tuple[int, int, int]:
        base = _align32(_HEADER.size)
        stride = _align32(self.frame_bytes + _FRAME_HEADER_BYTES)
        return base, base + stride, base + 2 * stride

    @property
    def size(self) -> int:
        return _align32(self.offsets[-1] + _FRAME_HEADER_BYTES + self.frame_bytes)

    def header(self) -> bytes:
        return _HEADER.pack(
            0, 0, _STARTING, *self.offsets, 0, self.width, self.height,
            10_000_000 // self.fps, *([0] * 8),
        )


class Mapping(Protocol):
    def write(self, offset: int, data: bytes) -> None: ...
    def publish(self, offset: int, value: int) -> None: ...
    def close(self) -> None: ...


class Win32Mapping:
    """Exclusive, page-file-backed mapping; never overwrite another producer."""

    def __init__(self, name: str, size: int) -> None:
        if sys.platform != "win32":
            raise RuntimeError("Direct OBS Virtual Camera output is supported on Windows only")
        from ctypes import wintypes

        try:
            from runtime import _obs_atomic
        except ImportError as exc:
            raise RuntimeError(
                "The Windows OBS atomic bridge is missing. For source checkouts, "
                "run python tools/build_obs_atomic.py with the Windows SDK/MSVC. "
                "Reinstall a verified candidate if using a packaged build."
            ) from exc
        self._exchange_u32 = _obs_atomic.exchange_u32

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self._kernel = kernel
        kernel.CreateFileMappingW.argtypes = (
            wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
            wintypes.DWORD, wintypes.DWORD, wintypes.LPCWSTR,
        )
        kernel.CreateFileMappingW.restype = wintypes.HANDLE
        kernel.MapViewOfFile.argtypes = (
            wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
            wintypes.DWORD, ctypes.c_size_t,
        )
        kernel.MapViewOfFile.restype = ctypes.c_void_p
        kernel.UnmapViewOfFile.argtypes = (ctypes.c_void_p,)
        kernel.UnmapViewOfFile.restype = wintypes.BOOL
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel.CloseHandle.restype = wintypes.BOOL

        if not 0 < size <= _UINT32_MAX:
            raise ValueError("Invalid OBS queue mapping size")
        self._size = size
        ctypes.set_last_error(0)
        self._handle = kernel.CreateFileMappingW(
            ctypes.c_void_p(-1), None, 0x04, 0, size, name,
        )
        last_error = ctypes.get_last_error()
        self._address = None
        if not self._handle:
            raise ctypes.WinError(last_error)
        if last_error == 183:  # ERROR_ALREADY_EXISTS is an atomic ownership check.
            self.close()
            raise RuntimeError("OBS Virtual Camera is already in use by another producer")
        self._address = kernel.MapViewOfFile(self._handle, 0x000F001F, 0, 0, size)
        if not self._address:
            error = ctypes.get_last_error()
            self.close()
            raise ctypes.WinError(error)

    def _pointer(self, offset: int, count: int) -> int:
        if self._address is None or offset < 0 or count < 0 or offset + count > self._size:
            raise ValueError("Write outside an open OBS queue")
        return self._address + offset

    def write(self, offset: int, data: bytes) -> None:
        ctypes.memmove(self._pointer(offset, len(data)), data, len(data))

    def publish(self, offset: int, value: int) -> None:
        if offset % 4:
            raise ValueError("OBS queue publication index is not aligned")
        # The compiled SDK intrinsic supplies a full memory barrier: frame
        # and timestamp writes complete before the reader sees the new index.
        # No DLL export or non-atomic fallback is assumed on Windows x64.
        target = ctypes.c_uint32.from_address(self._pointer(offset, 4))
        self._exchange_u32(target, value)

    def close(self) -> None:
        if self._address is not None:
            self._kernel.UnmapViewOfFile(self._address)
            self._address = None
        if self._handle:
            self._kernel.CloseHandle(self._handle)
            self._handle = None


class ObsFrameWriter:
    """Writer portion of the upstream OBS triple-buffer queue."""

    def __init__(self, layout: QueueLayout, mapping: Mapping) -> None:
        self.layout = layout
        self._mapping = mapping
        self._index = 0
        self._closed = False
        try:
            mapping.write(0, layout.header())
        except Exception:
            mapping.close()
            raise

    def send(self, nv12: bytes, timestamp_ns: int) -> None:
        if self._closed:
            raise RuntimeError("OBS output is closed")
        if len(nv12) != self.layout.frame_bytes:
            raise ValueError("Incorrect NV12 frame length")
        self._index = (self._index + 1) & _UINT32_MAX
        slot = self.layout.offsets[self._index % 3]
        self._mapping.publish(_WRITE_INDEX_OFFSET, self._index)
        self._mapping.write(slot, struct.pack("<Q", timestamp_ns))
        self._mapping.write(slot + _FRAME_HEADER_BYTES, nv12)
        self._mapping.publish(_READ_INDEX_OFFSET, self._index)
        self._mapping.publish(_STATE_OFFSET, _READY)

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            try:
                self._mapping.publish(_STATE_OFFSET, _STOPPING)
            finally:
                self._mapping.close()


def bgr_to_nv12(frame: np.ndarray, layout: QueueLayout) -> bytes:
    """Convert using existing OpenCV I420 conversion, then interleave U/V."""
    if frame.shape != (layout.height, layout.width, 3) or frame.dtype != np.uint8:
        raise ValueError("OBS frame must be a BGR uint8 array matching the output size")
    pixels = layout.width * layout.height
    i420 = cv2.cvtColor(frame, cv2.COLOR_BGR2YUV_I420).reshape(-1)
    result = np.empty(layout.frame_bytes, dtype=np.uint8)
    result[:pixels] = i420[:pixels]
    result[pixels::2] = i420[pixels:pixels + pixels // 4]
    result[pixels + 1::2] = i420[pixels + pixels // 4:]
    return result.tobytes()


def check_obs_registration() -> None:
    if sys.platform != "win32":
        raise RuntimeError("Direct OBS Virtual Camera output is supported on Windows only")
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, OBS_CLSID):
            pass
    except FileNotFoundError as exc:
        raise RuntimeError("OBS Virtual Camera is not registered; install OBS Studio") from exc


class ObsVirtualCamera:
    """Send BGR frames to the existing OBS camera (no OBS installation changes)."""

    device = OBS_DEVICE
    backend = "obs"

    def __init__(self, *, width: int, height: int, fps: int, device: str | None = None) -> None:
        if device and device != OBS_DEVICE:
            raise ValueError(f"Direct Windows output supports only {OBS_DEVICE!r}; use OBS Window Capture for other workflows")
        self.width, self.height, self.fps = width, height, fps
        self.layout = QueueLayout(width, height, fps)
        check_obs_registration()
        self._writer = ObsFrameWriter(self.layout, Win32Mapping(OBS_MAPPING, self.layout.size))

    def __enter__(self) -> "ObsVirtualCamera":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def prepare(self, frame: np.ndarray) -> bytes:
        return bgr_to_nv12(frame, self.layout)

    def send_nv12(self, nv12: bytes) -> None:
        self._writer.send(nv12, time.perf_counter_ns())

    def send(self, frame: np.ndarray) -> None:
        self.send_nv12(self.prepare(frame))

    def close(self) -> None:
        self._writer.close()
