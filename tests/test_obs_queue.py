"""Synthetic queue tests; no physical camera, model, virtual device or OBS required."""

import ctypes
import json
import mmap
import subprocess
import struct
import sys
import time
import uuid

import cv2
import numpy as np
import pytest

from runtime import obs_queue
from runtime.virtual_cam import VirtualCameraConfig, VirtualCameraSink


class MemoryMapping:
    def __init__(self, size):
        self.memory = bytearray(size)
        self.published = []
        self.closed = False

    def write(self, offset, data):
        assert offset + len(data) <= len(self.memory)
        self.memory[offset:offset + len(data)] = data

    def publish(self, offset, value):
        struct.pack_into("<I", self.memory, offset, value)
        self.published.append((offset, value))

    def close(self):
        self.closed = True


def read_observed_frame(buffer):
    """Independent OBS ABI reader: decode the published slot using header bytes."""
    write, read, state, offset0, offset1, offset2, kind, width, height = (
        struct.unpack_from("<9I", buffer)
    )
    assert kind == 0
    assert state == 2 and write == read
    slot = [offset0, offset1, offset2][read % 3]
    timestamp, = struct.unpack_from("<Q", buffer, slot)
    pixels = width * height * 3 // 2
    return read, timestamp, bytes(buffer[slot + 32:slot + 32 + pixels])


@pytest.mark.parametrize("width,height", [(1280, 720), (1920, 1080), (10, 6)])
def test_exact_obs_header_and_alignment(width, height):
    layout = obs_queue.QueueLayout(width, height, 60)
    h = layout.header()
    assert len(h) == 80
    assert struct.unpack_from("<3I", h) == (0, 0, 1)
    expected_offsets = (96, 96 + ((width * height * 3 // 2 + 63) & ~31),
                       96 + 2 * ((width * height * 3 // 2 + 63) & ~31))
    assert struct.unpack_from("<3I", h, 12) == expected_offsets
    assert struct.unpack_from("<3I", h, 24) == (0, width, height)
    assert struct.unpack_from("<Q", h, 40) == (166666,)
    assert all(x % 32 == 0 for x in layout.offsets) and layout.size % 32 == 0
    assert h[48:] == bytes(32)


@pytest.mark.parametrize("shape", [(3, 2, 30), (2, 3, 30), (0, 2, 30), (2, 2, 0),
                                   (100000, 100000, 30)])
def test_invalid_layout_fails_before_mapping(shape):
    with pytest.raises(ValueError):
        obs_queue.QueueLayout(*shape)


def test_frame_transport_order_triple_buffer_and_shutdown():
    layout = obs_queue.QueueLayout(8, 4, 30)
    mapping = MemoryMapping(layout.size)
    writer = obs_queue.ObsFrameWriter(layout, mapping)
    assert struct.unpack_from("<I", mapping.memory, 8) == (1,)
    for seq in range(1, 6):
        data = bytes([seq] * layout.frame_bytes)
        writer.send(data, 1000 + seq)
        assert read_observed_frame(mapping.memory) == (seq, 1000 + seq, data)
        assert mapping.published[-3:] == [(0, seq), (4, seq), (8, 2)]
    with pytest.raises(ValueError):
        writer.send(b"wrong", 2000)
    assert read_observed_frame(mapping.memory)[0] == 5
    writer.close()
    writer.close()
    assert mapping.closed and struct.unpack_from("<I", mapping.memory, 8) == (3,)
    with pytest.raises(RuntimeError):
        writer.send(data, 3000)


def test_bgr_nv12_preserves_color_and_size():
    layout = obs_queue.QueueLayout(8, 4, 30)
    bgr = np.zeros((4, 8, 3), dtype=np.uint8)
    bgr[:, :4] = (10, 80, 210)
    bgr[:, 4:] = (220, 110, 15)
    nv12 = obs_queue.bgr_to_nv12(bgr, layout)
    assert len(nv12) == 48
    actual = cv2.cvtColor(np.frombuffer(nv12, dtype=np.uint8).reshape(6, 8), cv2.COLOR_YUV2BGR_NV12)
    assert np.abs(actual.astype(np.int16) - bgr).max() <= 3


def test_registration_error_and_unsupported_name_are_actionable(monkeypatch):
    def missing():
        raise RuntimeError("OBS Virtual Camera is not registered")
    monkeypatch.setattr(obs_queue, "check_obs_registration", missing)
    with pytest.raises(RuntimeError, match="not registered"):
        obs_queue.ObsVirtualCamera(width=8, height=4, fps=30)
    with pytest.raises(ValueError, match="supports only"):
        obs_queue.ObsVirtualCamera(width=8, height=4, fps=30, device="Unity Video Capture")


def _wait_for(predicate, timeout=2):
    deadline = time.monotonic() + timeout
    while not predicate() and time.monotonic() < deadline:
        time.sleep(.005)
    assert predicate()


def test_disabled_sink_does_not_open_a_mapping(monkeypatch):
    def unexpected(*args):
        pytest.fail("Disabled sink opened a transport")
    monkeypatch.setattr(obs_queue, "Win32Mapping", unexpected)
    sink = VirtualCameraSink(VirtualCameraConfig(enabled=False))
    sink.start()
    sink.send(np.zeros((4, 8, 3), dtype=np.uint8))
    sink.stop()
    assert not sink.is_failed


def test_unavailable_obs_does_not_raise_into_live_pipeline(monkeypatch):
    def missing():
        raise RuntimeError("OBS Virtual Camera is not registered")
    monkeypatch.setattr(obs_queue, "check_obs_registration", missing)
    messages = []
    sink = VirtualCameraSink(VirtualCameraConfig(enabled=True, width=8, height=4), status_callback=messages.append)
    sink.start()
    _wait_for(lambda: sink.is_failed)
    sink.send(np.zeros((4, 8, 3), dtype=np.uint8))
    sink.stop()
    assert "Preview and Render remain available" in messages[-1]


def test_sink_resizes_synthetic_frame_repeats_and_stops(monkeypatch):
    mappings = []
    def factory(_name, size):
        mapping = MemoryMapping(size)
        mappings.append(mapping)
        return mapping
    monkeypatch.setattr(obs_queue, "Win32Mapping", factory)
    monkeypatch.setattr(obs_queue, "check_obs_registration", lambda: None)
    frame = np.full((8, 16, 3), (10, 80, 210), dtype=np.uint8)
    sink = VirtualCameraSink(VirtualCameraConfig(enabled=True, width=8, height=4, fps=60))
    sink.start()
    try:
        sink.send(frame)
        _wait_for(lambda: mappings and struct.unpack_from("<I", mappings[0].memory, 4)[0] >= 2)
        mapping = mappings[0]
        def stable_snapshot():
            snapshot = bytes(mapping.memory)
            return snapshot if struct.unpack_from("<I", snapshot, 0) == struct.unpack_from("<I", snapshot, 4) else None
        samples = []
        def has_stable_snapshot():
            snapshot = stable_snapshot()
            if snapshot is not None:
                samples.append(snapshot)
                return True
            return False
        _wait_for(has_stable_snapshot)
        _, timestamp, nv12 = read_observed_frame(samples[0])
        assert timestamp > 0
        expected = obs_queue.bgr_to_nv12(cv2.resize(frame, (8, 4)), obs_queue.QueueLayout(8, 4, 60))
        assert nv12 == expected
        # Same object identity is allowed for a NEW queued frame; it must be reconverted.
        frame[:] = (220, 110, 15)
        sink.send(frame)
        expected = obs_queue.bgr_to_nv12(cv2.resize(frame, (8, 4)), obs_queue.QueueLayout(8, 4, 60))
        _wait_for(lambda: expected in bytes(mapping.memory))
        assert not sink.is_failed
    finally:
        sink.stop()
    assert mapping.closed and struct.unpack_from("<I", mapping.memory, 8) == (3,)
    assert not sink._thread.is_alive()


@pytest.mark.skipif(sys.platform != "win32", reason="Requires native Windows named mappings")
def test_real_win32_mapping_with_independent_reader_and_collision():
    """Isolated Win32 IPC test with a random name, never the real OBS device."""
    name = "DlcSyntheticQueue-" + uuid.uuid4().hex
    layout = obs_queue.QueueLayout(8, 4, 30)
    mapping = obs_queue.Win32Mapping(name, layout.size)
    writer = obs_queue.ObsFrameWriter(layout, mapping)
    try:
        with mmap.mmap(-1, layout.size, tagname=name, access=mmap.ACCESS_READ) as reader:
            frame = bytes(range(layout.frame_bytes))
            for seq in range(1, 5):
                writer.send(frame, seq)
                assert read_observed_frame(reader) == (seq, seq, frame)
            with pytest.raises(RuntimeError, match="already in use"):
                obs_queue.Win32Mapping(name, layout.size)
            assert read_observed_frame(reader) == (4, 4, frame)
            writer.close()
            assert struct.unpack_from("<I", reader, 8) == (3,)
    finally:
        writer.close()
    # No handle remains after independent reader closes; restart is safe.
    replacement = obs_queue.Win32Mapping(name, layout.size)
    replacement.close()


@pytest.mark.skipif(sys.platform != "win32", reason="Requires compiled Windows atomic bridge")
def test_exchange_u32_previous_value_alignment_and_bounds():
    from runtime import _obs_atomic

    value = ctypes.c_uint32(0x80000000)
    assert _obs_atomic.exchange_u32(value, 0xffffffff) == 0x80000000
    assert value.value == 0xffffffff
    assert _obs_atomic.exchange_u32(value, 0) == 0xffffffff
    assert value.value == 0
    with pytest.raises(OverflowError):
        _obs_atomic.exchange_u32(value, -1)
    with pytest.raises(OverflowError):
        _obs_atomic.exchange_u32(value, 0x100000000)
    with pytest.raises((BufferError, TypeError)):
        _obs_atomic.exchange_u32(b"abcd", 1)
    with pytest.raises(ValueError, match="aligned writable four-byte"):
        _obs_atomic.exchange_u32(bytearray(3), 1)
    aligned = (ctypes.c_uint32 * 2)()
    misaligned = memoryview(aligned).cast("B")[1:5]
    with pytest.raises(ValueError, match="aligned writable four-byte"):
        _obs_atomic.exchange_u32(misaligned, 1)
    assert value.value == 0


@pytest.mark.skipif(sys.platform != "win32", reason="Requires native Windows named mappings")
def test_native_mapping_frame_visible_to_separate_process():
    """OBS-equivalent external reader, with a unique synthetic mapping only."""
    name = "DlcSyntheticQueue-" + uuid.uuid4().hex
    layout = obs_queue.QueueLayout(8, 4, 30)
    writer = obs_queue.ObsFrameWriter(layout, obs_queue.Win32Mapping(name, layout.size))
    frame = bytes(range(layout.frame_bytes))
    try:
        for seq in range(1, 5):
            writer.send(frame, seq * 1000)
        # Independently load the public OBS ABI with the standard library.
        # Child interprets header, slot and bytes without importing our writer.
        code = """
import json, mmap, struct, sys
with mmap.mmap(-1, int(sys.argv[2]), tagname=sys.argv[1], access=mmap.ACCESS_READ) as reader:
    write, read, state, a, b, c, kind, width, height = struct.unpack_from("<9I", reader)
    slot = [a, b, c][read % 3]
    timestamp, = struct.unpack_from("<Q", reader, slot)
    payload = bytes(reader[slot + 32:slot + 32 + width * height * 3 // 2])
    print(json.dumps([write, read, state, kind, width, height, timestamp, payload.hex()]))
"""
        result = subprocess.run(
            [sys.executable, "-c", code, name, str(layout.size)],
            capture_output=True, text=True, check=True, timeout=15,
        )
        assert json.loads(result.stdout) == [4, 4, 2, 0, 8, 4, 4000, frame.hex()]
    finally:
        writer.close()
