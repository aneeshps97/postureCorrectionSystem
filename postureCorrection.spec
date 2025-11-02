# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main\\postureCorrection.py'],
    pathex=[],
    binaries=[],
    datas=[('C:\\WorkSpaces\\myProject\\postureViewer\\pythonProject\\.venv\\lib\\site-packages\\mediapipe\\modules\\pose_landmark', 'mediapipe\\modules\\pose_landmark'), ('C:\\WorkSpaces\\myProject\\postureViewer\\pythonProject\\.venv\\lib\\site-packages\\mediapipe\\modules\\pose_detection', 'mediapipe\\modules\\pose_detection'), ('C:\\WorkSpaces\\myProject\\postureViewer\\pythonProject\\sound', 'sound')],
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
    name='postureCorrection',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
