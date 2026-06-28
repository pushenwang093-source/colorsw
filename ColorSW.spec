# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path


ROOT = Path(SPECPATH)


a = Analysis(
    [str(ROOT / "pyinstaller_entry.py")],
    pathex=[str(ROOT / "src")],
    binaries=[],
    datas=[
        (str(ROOT / "src" / "colorsw"), "src/colorsw"),
        (str(ROOT / "configs"), "configs"),
        (str(ROOT / "docs"), "docs"),
    ],
    hiddenimports=[
        "colorsw.cli",
        "colorsw.run_fast",
        "colorsw.run_reference",
        "colorsw.make_roi",
        "colorsw.inspect_fast",
        "colorsw.export_result",
        "numpy",
        "PIL",
        "PIL.Image",
        "PIL.ImageDraw",
        "cv2",
        "PySide6",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ColorSW",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ColorSW",
)
