#!/usr/bin/env python3
"""FatturaFlow — Gestione Fatture Professionale per macOS"""

import customtkinter as ctk
import sys
import os
from pathlib import Path

APP_DIR = Path.home() / "FatturaFlow"
DB_PATH  = APP_DIR / "database" / "fatturaflow.db"
PDF_DIR  = APP_DIR / "PDF"
ASSETS_DIR = APP_DIR / "assets"

for d in [APP_DIR / "database", PDF_DIR, ASSETS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

BASE_DIR = Path(__file__).parent.absolute()
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.db_manager import DatabaseManager
from ui.main_window import MainWindow


def main():
    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")

    db = DatabaseManager(str(DB_PATH))
    db.initialize()

    app = MainWindow(db=db, pdf_dir=str(PDF_DIR), assets_dir=str(ASSETS_DIR))
    app.mainloop()


if __name__ == "__main__":
    main()
