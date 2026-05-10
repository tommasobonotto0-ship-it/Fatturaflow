"""Finestra principale di FatturaFlow."""

import customtkinter as ctk
from tkinter import messagebox

from ui.fattura_form import FatturaForm
from ui.archivio_panel import ArchivioPanel
from ui.statistiche_panel import StatistichePanel
from ui.ai_panel import AIPanel
from ui.impostazioni_dialog import ImpostazioniDialog


class MainWindow(ctk.CTk):
    def __init__(self, db, pdf_dir: str, assets_dir: str):
        super().__init__()
        self.db = db
        self.pdf_dir = pdf_dir
        self.assets_dir = assets_dir

        self.title("FatturaFlow")
        self.geometry("1440x900")
        self.minsize(1200, 700)

        self._build_ui()
        self.after(100, self._initial_load)

    # ------------------------------------------------------------------ #
    #  Layout                                                              #
    # ------------------------------------------------------------------ #
    def _build_ui(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        # ── Top bar ───────────────────────────────────────────────────
        topbar = ctk.CTkFrame(self, height=58, corner_radius=0,
                               fg_color=("gray15", "gray10"))
        topbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        topbar.grid_propagate(False)
        topbar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            topbar, text="⚡ FatturaFlow",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=("#ffffff", "#ffffff")
        ).grid(row=0, column=0, padx=20, pady=14, sticky="w")

        # Pulsanti top-right
        btn_frame = ctk.CTkFrame(topbar, fg_color="transparent")
        btn_frame.grid(row=0, column=2, padx=16, pady=10, sticky="e")

        ctk.CTkButton(
            btn_frame, text="+ Nuova Fattura", width=150, height=34,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._nuova_fattura
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_frame, text="⚙ Impostazioni", width=140, height=34,
            fg_color="transparent", border_width=1,
            font=ctk.CTkFont(size=13),
            command=self._apri_impostazioni
        ).pack(side="left")

        # ── Left panel (form fattura) ──────────────────────────────────
        self.left_panel = ctk.CTkFrame(
            self, width=660, corner_radius=0,
            fg_color=("gray97", "gray17")
        )
        self.left_panel.grid(row=1, column=0, sticky="nsew")
        self.left_panel.grid_propagate(False)
        self.left_panel.grid_rowconfigure(0, weight=1)
        self.left_panel.grid_columnconfigure(0, weight=1)

        self.fattura_form = FatturaForm(
            self.left_panel, db=self.db,
            pdf_dir=self.pdf_dir, assets_dir=self.assets_dir,
            on_saved=self._on_fattura_saved
        )
        self.fattura_form.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)

        # ── Right panel (tab view) ─────────────────────────────────────
        self.right_panel = ctk.CTkFrame(self, corner_radius=0,
                                         fg_color=("gray93", "gray13"))
        self.right_panel.grid(row=1, column=1, sticky="nsew")
        self.right_panel.grid_rowconfigure(0, weight=1)
        self.right_panel.grid_columnconfigure(0, weight=1)

        self.tab_view = ctk.CTkTabview(
            self.right_panel, corner_radius=8,
            fg_color=("gray93", "gray13"),
            segmented_button_selected_color=("#2d6a9f", "#2d6a9f"),
            segmented_button_selected_hover_color=("#1a3a5c", "#1a5080"),
        )
        self.tab_view.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        self.tab_view.add("📁  Archivio")
        self.tab_view.add("📊  Statistiche")
        self.tab_view.add("🤖  AI Assistant")

        self.archivio = ArchivioPanel(
            self.tab_view.tab("📁  Archivio"),
            db=self.db,
            on_edit=self._load_fattura_for_edit,
            on_new=self._nuova_fattura,
        )
        self.archivio.pack(fill="both", expand=True)

        self.statistiche = StatistichePanel(
            self.tab_view.tab("📊  Statistiche"),
            db=self.db
        )
        self.statistiche.pack(fill="both", expand=True)

        self.ai_panel = AIPanel(
            self.tab_view.tab("🤖  AI Assistant"),
            db=self.db,
            on_apply=self._apply_ai_data
        )
        self.ai_panel.pack(fill="both", expand=True)

    # ------------------------------------------------------------------ #
    #  Actions                                                             #
    # ------------------------------------------------------------------ #
    def _initial_load(self):
        self.archivio.refresh()
        self.statistiche.refresh()

    def _nuova_fattura(self):
        self.fattura_form.reset()

    def _load_fattura_for_edit(self, fattura_id: int):
        self.fattura_form.load_fattura(fattura_id)

    def _on_fattura_saved(self):
        self.archivio.refresh()
        self.statistiche.refresh()

    def _apply_ai_data(self, data: dict):
        self.fattura_form.apply_data(data)

    def _apri_impostazioni(self):
        ImpostazioniDialog(self, db=self.db, assets_dir=self.assets_dir)
