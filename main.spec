# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

import rapidocr

sys.modules['FixTk'] = None

block_cipher = None

package_name = "rapidocr"
install_dir = Path(rapidocr.__file__).resolve().parent

onnx_paths = list(install_dir.rglob("*.onnx"))
yaml_paths = list(install_dir.rglob("*.yaml"))

onnx_add_data = [(str(v.parent), f"{package_name}/{v.parent.name}") for v in onnx_paths]

yaml_add_data = []
for v in yaml_paths:
    if package_name == v.parent.name:
        yaml_add_data.append((str(v.parent / "*.yaml"), package_name))
    else:
        yaml_add_data.append(
            (str(v.parent / "*.yaml"), f"{package_name}/{v.parent.name}")
        )

add_data = list(set(yaml_add_data + onnx_add_data))

hiddenimports = []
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
