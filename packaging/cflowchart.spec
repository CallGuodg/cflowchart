# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Windows one-file build.

One file, not a directory: the thing people download is a single
``cflowchart.exe`` they can drop anywhere.  That costs a second of start-up
(unpacking to a temp dir) and buys a distribution story with no "keep these
five folders together" instructions.

Build with:  python packaging/build.py
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).parent
SRC = ROOT / "src"

# The web assets are read from disk at runtime (see web._assets_dir), so they
# have to sit at the same relative path inside the bundle.
datas = [(str(SRC / "cflowchart" / "web_assets"), "cflowchart/web_assets")]
binaries = []
hiddenimports = []

# Both tree-sitter packages ship a compiled extension; PyInstaller's static
# analysis does not always see them because they are imported by the language
# loader rather than at module import time.
for package in ("tree_sitter", "tree_sitter_c"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

a = Analysis(
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(SRC)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    # Everything below is unreachable from this program and only adds weight
    # to a file users download over a slow link.  `email` is NOT excluded:
    # http.server imports it.
    excludes=[
        "tkinter",
        "_tkinter",
        "unittest",
        "doctest",
        "pydoc",
        "test",
        "lib2to3",
        "distutils",
        "setuptools",
        "pip",
        "sqlite3",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="cflowchart",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    runtime_tmpdir=None,
    # Console, not windowed: the same binary is the CLI.  Double-clicking it
    # opens the editor (cli.main detects a frozen build with no arguments)
    # and the window shows the URL while the server runs.
    console=True,
    disable_windowed_traceback=False,
    icon=str(ROOT / "packaging" / "icon.ico"),
    version=str(ROOT / "packaging" / "version_info.txt"),
)
