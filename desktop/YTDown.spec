# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for building the standalone Windows YTDown.exe desktop app."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

SPEC_DIR = Path(SPECPATH).resolve()
ROOT_DIR = SPEC_DIR.parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
ICON_FILE = SPEC_DIR / "assets" / "ytdown.ico"

if not FRONTEND_DIST.is_dir():
    raise SystemExit(
        f"Frontend production build not found at {FRONTEND_DIST}. "
        "Run 'npm run build' in frontend/ or use build-exe.ps1."
    )

datas = [
    (str(FRONTEND_DIST), "frontend/dist"),
    (str(ICON_FILE), "desktop/assets"),
]
binaries = []
hiddenimports = [
    # FastAPI & Uvicorn runtime modules
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.http.httptools_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
    "anyio._backends._asyncio",
    "pydantic",
    "pydantic_core",
    "dotenv",
    "certifi",
    "mutagen",
    "brotli",
    "Cryptodome",
]

# Collect native WebView2 / pythonnet / clr_loader assemblies & DLLs
for pkg in ("webview", "pythonnet", "clr_loader"):
    pkg_datas, pkg_bins, pkg_hidden = collect_all(pkg)
    datas += pkg_datas
    binaries += pkg_bins
    hiddenimports += pkg_hidden

# Collect yt-dlp JS challenge solver scripts and CA certificates
datas += collect_data_files("yt_dlp_ejs")
datas += collect_data_files("certifi")
hiddenimports += collect_submodules("app")
hiddenimports += collect_submodules("yt_dlp_ejs")

a = Analysis(
    [str(SPEC_DIR / "main.py")],
    pathex=[str(ROOT_DIR), str(BACKEND_DIR)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "unittest"],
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
    name="YTDown",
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
    icon=str(ICON_FILE),
)

