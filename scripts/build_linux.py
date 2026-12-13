#!/usr/bin/env python3
"""Build the Linux onedir package for AALC.

The Windows build lives in ``scripts/build.py``.  This script keeps the Linux
artifact self-contained: PyInstaller bundles Python/Qt/OCR dependencies, while
``assets``, translations and the version marker are copied next to the
executable.  System tools such as ``gamescope`` and ``7z`` are intentionally
not bundled.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

import PyInstaller.__main__

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"
APP_NAME = "AALC"


def _run(command: list[str], *, cwd: Path = ROOT) -> None:
    subprocess.run(command, cwd=cwd, check=True)


def _lrelease_command() -> str:
    executable = shutil.which("pyside6-lrelease")
    if executable:
        return executable

    # Fall back to the lrelease shipped next to the active interpreter.
    candidate = Path(sys.executable).parent / "pyside6-lrelease"
    if candidate.exists():
        return str(candidate)
    raise SystemExit("pyside6-lrelease not found; run this script in the project virtualenv")


def _copy_runtime_files(version: str) -> Path:
    app_dir = DIST / APP_NAME
    if not app_dir.is_dir():
        raise SystemExit(f"PyInstaller did not create {app_dir}")

    shutil.copy2(ROOT / "README.md", app_dir / "README.md")
    shutil.copy2(ROOT / "LICENSE", app_dir / "LICENSE")
    shutil.copytree(ROOT / "assets", app_dir / "assets", dirs_exist_ok=True)

    i18n_dir = app_dir / "i18n"
    i18n_dir.mkdir(parents=True, exist_ok=True)
    lrelease = _lrelease_command()
    for ts_file in sorted((ROOT / "i18n").glob("*.ts")):
        qm_file = i18n_dir / ts_file.with_suffix(".qm").name
        _run([lrelease, str(ts_file), "-qm", str(qm_file)])

    (app_dir / "assets" / "config" / "version.txt").write_text(version, encoding="utf-8")
    return app_dir


def _prune_bundle(app_dir: Path) -> None:
    internal = app_dir / "_internal"
    if not internal.is_dir():
        return

    # Qt translations and the unused RapidOCR v5 models are the largest safe
    # removals; everything else is kept so a bundled dependency can never
    # disappear just to save a few megabytes.
    for relative in ("PySide6/translations", "PySide6/Qt/translations"):
        shutil.rmtree(internal / relative, ignore_errors=True)

    models_dir = internal / "rapidocr" / "models"
    if models_dir.is_dir():
        for model in models_dir.glob("ch_PP-OCRv5*.onnx"):
            model.unlink(missing_ok=True)


def _make_archives(version: str) -> list[Path]:
    base = f"{APP_NAME}_{version}_linux_x86_64"
    archives: list[Path] = []

    # .tar.gz is the universal asset: Ark and older archive managers handle it
    # without extra codecs.  Keep .tar.zst as a smaller optional download when
    # zstd is available.
    gzip_archive = DIST / f"{base}.tar.gz"
    gzip_archive.unlink(missing_ok=True)
    _run(["tar", "-czf", str(gzip_archive), "-C", str(DIST), APP_NAME])
    archives.append(gzip_archive)

    if shutil.which("zstd"):
        zstd_archive = DIST / f"{base}.tar.zst"
        zstd_archive.unlink(missing_ok=True)
        _run(["tar", "--zstd", "-cf", str(zstd_archive), "-C", str(DIST), APP_NAME])
        archives.append(zstd_archive)

    return archives


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the AALC Linux package")
    parser.add_argument("--version", default="dev", help="version written into assets/config/version.txt")
    parser.add_argument("--skip-clean", action="store_true", help="keep previous build/dist directories")
    args = parser.parse_args()

    if sys.platform != "linux":
        raise SystemExit("scripts/build_linux.py must run on Linux")

    # main.spec uses paths relative to the repository root (main.py, assets).
    os.chdir(ROOT)

    if not args.skip_clean:
        shutil.rmtree(DIST, ignore_errors=True)
        shutil.rmtree(BUILD, ignore_errors=True)

    PyInstaller.__main__.run(
        [
            str(ROOT / "main.spec"),
            "--noconfirm",
            "--distpath",
            str(DIST),
            "--workpath",
            str(BUILD),
        ]
    )

    app_dir = _copy_runtime_files(args.version)
    _prune_bundle(app_dir)
    archives = _make_archives(args.version)

    for archive in archives:
        size_mb = archive.stat().st_size / (1024 * 1024)
        sys.stdout.write(f"Built {archive} ({size_mb:.1f} MiB)\n")
    sys.stdout.write(f"Run with: {app_dir / APP_NAME}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
