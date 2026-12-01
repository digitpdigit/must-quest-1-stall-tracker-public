# -*- mode: python ; coding: utf-8 -*-
"""One-file console exe. Entry is the workbook builder, not main.py."""
from pathlib import Path

entry = str(Path(SPEC).resolve().parent / "build_stall_workbook.py")

a = Analysis(
    [entry],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=["windows_curses"],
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
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="stall_alerter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
