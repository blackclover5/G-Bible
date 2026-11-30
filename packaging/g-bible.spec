# PyInstaller spec for the packaged Windows/macOS builds.
# Build on the target OS: PyInstaller cannot cross-compile.
# -*- mode: python ; coding: utf-8 -*-
import os

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
ICON = os.environ.get("GBIBLE_ICON", "")

datas = [
    (os.path.join(ROOT, "gbible", "web"), "gbible/web"),
    (os.path.join(ROOT, "gbible", "data"), "gbible/data"),
    (os.path.join(ROOT, "gbible", "store", "data"), "gbible/store/data"),
    (os.path.join(ROOT, "tools"), "tools"),
    (os.path.join(ROOT, "README.md"), "."),
]

a = Analysis(
    [os.path.join(ROOT, "packaging", "desktop_main.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=[
        "cryptography", "cryptography.fernet",
        "webview", "webview.platforms",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="G-Bible",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=ICON or None,
)

coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False,
    upx=False,
    name="G-Bible",
)

app = BUNDLE(
    coll,
    name="G-Bible.app",
    icon=ICON or None,
    bundle_identifier="io.github.blackclover5.G-Bible",
    info_plist={
        "CFBundleName": "G-Bible",
        "CFBundleDisplayName": "G-Bible",
        "CFBundleShortVersionString": "1.0.4",
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "10.15",
    },
)
