# -*- mode: python ; coding: utf-8 -*-
"""
FatturaFlow — PyInstaller spec file per macOS
"""

import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

PROJECT = Path(SPECPATH)

# ── Raccogli dati e hidden imports ────────────────────────────────────────────

ctk_datas, ctk_binaries, ctk_hiddenimports = collect_all("customtkinter")
mpl_datas, mpl_binaries, mpl_hiddenimports = collect_all("matplotlib")
pil_datas, pil_binaries, pil_hiddenimports = collect_all("PIL")
rl_datas,  rl_binaries,  rl_hiddenimports  = collect_all("reportlab")

all_datas = (
    ctk_datas + mpl_datas + pil_datas + rl_datas
    + collect_data_files("tkinter")
)

all_binaries = ctk_binaries + mpl_binaries + pil_binaries + rl_binaries

all_hidden = list(set(
    ctk_hiddenimports
    + mpl_hiddenimports
    + pil_hiddenimports
    + rl_hiddenimports
    + collect_submodules("reportlab")
    + collect_submodules("matplotlib")
    + [
        "matplotlib.backends.backend_tkagg",
        "matplotlib.backends._backend_tk",
        "PIL._tkinter_finder",
        "tkinter",
        "tkinter.ttk",
        "_tkinter",
        "openai",
        "httpx",
        "sqlite3",
    ]
))

# ── Analisi ───────────────────────────────────────────────────────────────────

a = Analysis(
    [str(PROJECT / "main.py")],
    pathex=[str(PROJECT)],
    binaries=all_binaries,
    datas=all_datas + [
        (str(PROJECT / "assets"), "assets"),
    ],
    hiddenimports=all_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["_bootlocale"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FatturaFlow",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,      # Nessuna finestra terminale
    disable_windowed_traceback=False,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="FatturaFlow",
)

app = BUNDLE(
    coll,
    name="FatturaFlow.app",
    icon=None,                   # Aggiungi percorso .icns se ce l'hai
    bundle_identifier="it.fatturaflow.app",
    info_plist={
        "CFBundleName":              "FatturaFlow",
        "CFBundleDisplayName":       "FatturaFlow",
        "CFBundleVersion":           "1.0.0",
        "CFBundleShortVersionString":"1.0.0",
        "NSHighResolutionCapable":   True,
        "NSRequiresAquaSystemAppearance": False,   # Supporto dark mode
        "LSMinimumSystemVersion":    "11.0",
        "CFBundleDocumentTypes":     [],
    },
)
