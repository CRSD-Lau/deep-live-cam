"""Reject excluded packages in source profiles and both frozen executables."""

from __future__ import annotations

import argparse
import ast
import hashlib
import re
import zipfile
from collections.abc import Iterable
from pathlib import Path


FORBIDDEN_PACKAGES = ("pip", "torch", "torchvision", "torchaudio", "pyvirtualcam")
CAMERA_ARCHIVE_MARKER = "Legacy pyvirtualcam package and native backend scan: PASS"
EXECUTABLES = ("DeepLiveCamStudio.exe", "DeepLiveCamStudioCLI.exe")
ATOMIC_HELPER_PATH = "_internal/runtime/_obs_atomic.cp311-win_amd64.pyd"
CAMERA_PAYLOAD_FILES = (*EXECUTABLES, ATOMIC_HELPER_PATH)
ATOMIC_SOURCE_ENTRIES = ("runtime/obs_atomic.c", "tools/build_obs_atomic.py")
LOCK_PATHS = (
    "requirements.txt",
    "requirements-directml.txt",
    "requirements-locks/windows-cuda-py311.lock",
    "requirements-locks/windows-directml-py311.lock",
)


def camera_package_path(name: str) -> bool:
    """Recognize package/metadata paths, including the old backend modules."""
    return any(
        part == "pyvirtualcam"
        or part.startswith(("pyvirtualcam.", "pyvirtualcam-", "_native_windows_obs.", "_native_windows_unity_capture."))
        or part in {"_native_windows_obs", "_native_windows_unity_capture"}
        for part in name.lower().replace("\\", "/").split("/")
    )


def camera_requirement_present(text: str) -> bool:
    return bool(re.search(r"(?im)^[ \t]*pyvirtualcam(?=$|[ \t<>=!~;@\[])", text))


def camera_path_failures(paths: Iterable[str]) -> list[str]:
    return [
        f"Forbidden legacy virtual-camera package path: {name}"
        for name in sorted(set(paths)) if camera_package_path(name)
    ]


def source_camera_failures(root: Path) -> list[str]:
    failures = []
    for relative in LOCK_PATHS:
        path = root / relative
        if not path.is_file():
            failures.append(f"Missing dependency profile for legacy camera check: {relative}")
        elif camera_requirement_present(path.read_text(encoding="utf-8-sig")):
            failures.append(f"Forbidden pyvirtualcam dependency in {relative}")
    sources = list((root / "runtime").rglob("*.py"))
    sources.extend((root / "modules").rglob("*.py"))
    sources.append(root / "tools/check_obs_virtualcam.py")
    for path in sources:
        if not path.is_file():
            failures.append(f"Missing source for legacy camera check: {path.relative_to(root)}")
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        except (OSError, SyntaxError) as exc:
            failures.append(f"Cannot check imports in {path.relative_to(root)}: {exc}")
            continue
        for node in ast.walk(tree):
            imported = []
            if isinstance(node, ast.Import):
                imported.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.append(node.module or "")
            elif isinstance(node, ast.Call) and node.args:
                func = node.func
                if (
                    (isinstance(func, ast.Name) and func.id in {"__import__", "import_module"})
                    or (isinstance(func, ast.Attribute) and func.attr == "import_module")
                ) and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                    imported.append(node.args[0].value)
            if any(camera_package_path(name) for name in imported):
                failures.append(f"Forbidden pyvirtualcam import in {path.relative_to(root)}:{node.lineno}")
    return failures


def source_archive_camera_failures(path: Path, app_version: str) -> list[str]:
    prefix = f"DeepLiveCamStudio-{app_version}-source/"
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        failures = camera_path_failures(names)
        for name in names:
            basename = name.lower().replace("\\", "/").rsplit("/", 1)[-1]
            if basename.startswith("_obs_atomic") and basename.endswith(".pyd"):
                failures.append(f"Generated native OBS helper must not be in the source archive: {name}")
        for relative in ATOMIC_SOURCE_ENTRIES:
            if names.count(prefix + relative) != 1:
                failures.append(f"Missing or ambiguous OBS atomic helper source: {relative}")
        for relative in LOCK_PATHS:
            entry = prefix + relative
            if names.count(entry) != 1:
                failures.append(f"Missing or ambiguous source dependency profile: {relative}")
            elif camera_requirement_present(archive.read(entry).decode("utf-8-sig")):
                failures.append(f"Forbidden pyvirtualcam dependency in archived {relative}")
        return failures


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def camera_manifest_line(filename: str, digest: str) -> str:
    description = "Native OBS atomic helper SHA-256" if filename == ATOMIC_HELPER_PATH else "Frozen archive SHA-256"
    return f"- {description} (`{filename}`): `{digest.upper()}`"


def camera_manifest_failures(text: str, payload_hashes: dict[str, str]) -> list[str]:
    failures = []
    if f"- {CAMERA_ARCHIVE_MARKER}" not in text.splitlines():
        failures.append("Missing successful legacy virtual-camera archive scan in bundle manifest")
    for filename in CAMERA_PAYLOAD_FILES:
        digest = payload_hashes.get(filename)
        if not digest or camera_manifest_line(filename, digest) not in text.splitlines():
            description = "native OBS atomic helper" if filename == ATOMIC_HELPER_PATH else "frozen archive"
            failures.append(f"Missing or stale {description} SHA-256 evidence: {filename}")
    return failures


def check(dist: Path, reader_type=None) -> list[str]:
    # Import lazily so source/manifest checks work on an ordinary release host.
    if reader_type is None:
        from PyInstaller.archive.readers import CArchiveReader
        reader_type = CArchiveReader

    failures = []
    for package in FORBIDDEN_PACKAGES:
        if package != "pyvirtualcam" and (dist / "_internal" / package).exists():
            failures.append(f"External runtime contains forbidden package: {package}")
    failures.extend(camera_path_failures(path.relative_to(dist).as_posix() for path in dist.rglob("*")))
    if not (dist / ATOMIC_HELPER_PATH).is_file():
        failures.append(f"Frozen runtime missing native OBS atomic helper: {ATOMIC_HELPER_PATH}")
    for filename in EXECUTABLES:
        archive = reader_type(str(dist / filename))
        for entry in getattr(archive, "toc", {}):
            if camera_package_path(entry):
                failures.append(f"{filename} contains forbidden archive entry: {entry}")
        pyz = archive.open_embedded_archive("PYZ.pyz")
        for module in pyz.toc:
            if any(module == package or module.startswith(package + ".") for package in FORBIDDEN_PACKAGES) or camera_package_path(module):
                failures.append(f"{filename} embeds forbidden module: {module}")
        if "runtime.obs_queue" not in pyz.toc:
            failures.append(f"{filename} does not embed the reviewed OBS queue producer")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path)
    parser.add_argument("--repo-root", type=Path)
    args = parser.parse_args()
    if not args.dist and not args.repo_root:
        parser.error("Specify --dist and/or --repo-root")
    failures = []
    if args.repo_root:
        failures.extend(source_camera_failures(args.repo_root))
    if args.dist:
        failures.extend(check(args.dist))
    for failure in failures:
        print(failure)
    if failures:
        return 1
    if args.repo_root:
        print("Maintained runtime manifests and locks exclude pyvirtualcam.")
    if args.dist:
        print("Both executable archives exclude pip, Torch Python packages and pyvirtualcam, and include the OBS queue producer and native atomic helper.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
