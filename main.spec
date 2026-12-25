# -*- mode: python ; coding: utf-8 -*-
import sys
from hashlib import file_digest
from pathlib import Path

import rapidocr

sys.modules['FixTk'] = None

block_cipher = None

# 3.10.1 的安装包只自带 v6 检测和识别模型。按项目配置预取 v4，构建时校验并只收集这两个文件。
rapidocr.download_models(Path(SPECPATH) / "assets/config/default_rapidocr.yaml")
install_dir = Path(rapidocr.__file__).resolve().parent
model_hashes = {
    "ch_PP-OCRv4_det_mobile.onnx": "d2a7720d45a54257208b1e13e36a8479894cb74155a5efe29462512d42f49da9",
    "ch_PP-OCRv4_rec_mobile.onnx": "48fc40f24f6d2a207a2b1091d3437eb3cc3eb6b676dc3ef9c37384005483683b",
}
add_data = [(str(install_dir / "*.yaml"), "rapidocr")]
for filename, checksum in model_hashes.items():
    model = install_dir / "models" / filename
    with model.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != checksum:
            raise ValueError(f"OCR 模型校验失败，停止打包：{model}")
    add_data.append((str(model), "rapidocr/models"))

# 3.10.1 通过 __getattr__ 按需导入 RapidOCR。
hiddenimports = ["rapidocr.main"]
if sys.platform.startswith("linux"):
    # pynput picks keyboard/mouse._xorg at runtime. Its PyInstaller hook uses
    # collect_submodules(), which imports the backend; on a headless build
    # machine that import fails without DISPLAY, so the X11 backend would be
    # silently omitted. Force the runtime X11 modules into the bundle.
    hiddenimports += [
        "pynput.keyboard._xorg",
        "pynput.mouse._xorg",
        "pynput._util.xorg",
        "pynput._util.xorg_keysyms",
        "Xlib",
        "Xlib.display",
        "Xlib.ext",
        "Xlib.ext.randr",
        "Xlib.ext.xtest",
        "Xlib.keysymdef",
        "Xlib.keysymdef.xkb",
        "Xlib.protocol",
        "Xlib.X",
        "Xlib.XK",
    ]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=add_data,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['FixTk', 'tcl', 'tk', '_tkinter', 'tkinter', 'Tkinter'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe_options = {
    "name": "AALC",
    "debug": False,
    "bootloader_ignore_signals": False,
    "strip": False,
    "upx": False,
    "console": False,
    "disable_windowed_traceback": False,
    "argv_emulation": False,
    "target_arch": None,
    "codesign_identity": None,
    "entitlements_file": None,
}
if sys.platform == "win32":
    # UAC manifest and the .ico are Windows-only; Linux builds do not request
    # elevation and use the default PyInstaller executable icon.
    exe_options["uac_admin"] = True
    exe_options["icon"] = "./assets/logo/my_icon_256X256.ico"

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    **exe_options,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="AALC",
)
