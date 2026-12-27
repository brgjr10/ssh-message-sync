# -*- mode: python ; coding: utf-8 -*-
#
# Reproducible build command:
#   pyinstaller sms-viewer.spec --name sms-viewer.bin --distpath sms-viewer-dist
# Outputs the tracked artifact path: sms-viewer-dist/sms-viewer.bin


a = Analysis(
    ['sms-viewer/main.py'],
    pathex=[],
    binaries=[],
    datas=[('sms-viewer-dist/sms-viewer.svg', '.')],
    hiddenimports=[],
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
    a.datas,
    [],
    name='sms-viewer',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='sms-viewer-dist/sms-viewer.svg',
)
