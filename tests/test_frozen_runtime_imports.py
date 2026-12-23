from types import SimpleNamespace

from tools import check_frozen_runtime_imports as frozen


def reader_with(modules):
    class Reader:
        def __init__(self, path):
            self.path = path

        def open_embedded_archive(self, name):
            assert name == "PYZ.pyz"
            filename = self.path.rsplit("\\", 1)[-1].rsplit("/", 1)[-1]
            return SimpleNamespace(toc=["runtime.obs_queue", *modules[filename]])
    return Reader


def test_embedded_vendor_rejected_even_without_external_pip_directory(tmp_path):
    reader = reader_with({
        "DeepLiveCamStudio.exe": ["modules.core", "pip._vendor.certifi"],
        "DeepLiveCamStudioCLI.exe": ["modules.core", "torch.jit"],
    })
    failures = frozen.check(tmp_path, reader)
    assert any("DeepLiveCamStudio.exe embeds forbidden module: pip._vendor.certifi" in item for item in failures)
    assert any("DeepLiveCamStudioCLI.exe embeds forbidden module: torch.jit" in item for item in failures)


def test_patched_main_certifi_is_allowed_but_external_pip_is_rejected(tmp_path):
    reader = reader_with({name: ["PIL", "certifi", "filelock", "setuptools"] for name in
                          ("DeepLiveCamStudio.exe", "DeepLiveCamStudioCLI.exe")})
    assert frozen.check(tmp_path, reader) == []
    (tmp_path / "_internal/pip").mkdir(parents=True)
    assert frozen.check(tmp_path, reader) == ["External runtime contains forbidden package: pip"]


def test_camera_native_payload_and_embedded_module_are_rejected(tmp_path):
    reader = reader_with({
        "DeepLiveCamStudio.exe": ["pyvirtualcam.camera"],
        "DeepLiveCamStudioCLI.exe": ["modules.core"],
    })
    native = tmp_path / "_internal/pyvirtualcam/_native_windows_obs.cp311-win_amd64.pyd"
    native.parent.mkdir(parents=True)
    native.write_bytes(b"synthetic")
    failures = frozen.check(tmp_path, reader)
    assert any("forbidden module: pyvirtualcam.camera" in item for item in failures)
    assert any("forbidden legacy virtual-camera package path".lower() in item.lower() for item in failures)
    assert frozen.camera_package_path("_internal\\_native_windows_unity_capture.cp311-win_amd64.pyd")
    assert frozen.camera_package_path("_internal/pyvirtualcam-0.15.0.dist-info/METADATA")


def test_source_gate_detects_dependency_and_dynamic_import(tmp_path):
    for relative in frozen.LOCK_PATHS:
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("numpy==1.26.4")
    tool = tmp_path / "tools/check_obs_virtualcam.py"
    tool.parent.mkdir()
    tool.write_text("from runtime.obs_queue import ObsVirtualCamera")
    assert not frozen.source_camera_failures(tmp_path)
    (tmp_path / frozen.LOCK_PATHS[-1]).write_text("PyVirtualCam==0.15.0")
    tool.write_text('import importlib\nimportlib.import_module("pyvirtualcam")')
    failures = frozen.source_camera_failures(tmp_path)
    assert any("Forbidden pyvirtualcam dependency" in item for item in failures)
    assert any("Forbidden pyvirtualcam import" in item for item in failures)
