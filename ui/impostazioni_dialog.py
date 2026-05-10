"""Dialog impostazioni applicazione."""

from __future__ import annotations
import os
from tkinter import messagebox, filedialog

import customtkinter as ctk


class ImpostazioniDialog(ctk.CTkToplevel):
    def __init__(self, parent, db, assets_dir: str):
        super().__init__(parent)
        self.db = db
        self.assets_dir = assets_dir

        self.title("Impostazioni — FatturaFlow")
        self.geometry("640x720")
        self.resizable(False, False)
        self.grab_set()
        self.lift()

        self._build()
        self._load()

    # ── Build ──────────────────────────────────────────────────────────
    def _build(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        scroll = ctk.CTkScrollableFrame(self, corner_radius=0)
        scroll.grid(row=0, column=0, sticky="nsew")
        scroll.grid_columnconfigure(0, weight=1)
        self.scroll = scroll

        def section(title):
            f = ctk.CTkFrame(scroll, fg_color=("gray88", "gray22"),
                              corner_radius=6, height=30)
            f.pack(fill="x", pady=(14, 4), padx=12)
            f.pack_propagate(False)
            ctk.CTkLabel(f, text=title,
                          font=ctk.CTkFont(size=12, weight="bold"),
                          text_color=("#1a3a5c", "#7ab3d6")).pack(
                side="left", padx=12, pady=6)

        def field(label, key, placeholder="", width=380):
            row = ctk.CTkFrame(scroll, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=3)
            ctk.CTkLabel(row, text=label, width=160,
                          font=ctk.CTkFont(size=11),
                          anchor="w").pack(side="left")
            e = ctk.CTkEntry(row, placeholder_text=placeholder,
                              width=width, height=32, corner_radius=8)
            e.pack(side="left")
            self._entries[key] = e
            return e

        self._entries: dict[str, ctk.CTkEntry] = {}

        # ── Dati emittente ─────────────────────────────────────────
        section("👤  Dati Emittente (tua azienda/studio)")
        field("Nome *",            "emittente_nome",      "Es. DOTT.SSA BORRONI FEDERICA")
        field("Titolo / Qualifica","emittente_titolo",    "Es. Psicologa - Psicoterapeuta")
        field("Indirizzo",         "emittente_indirizzo", "Es. Viale E. Bezzi 75")
        field("Città e CAP",       "emittente_citta",     "Es. 20146 Milano")
        field("Codice Fiscale",    "emittente_cf",        "Es. BRRFRC69A60F205R")
        field("Partita IVA",       "emittente_piva",      "Es. 11821790968")
        field("IBAN",              "emittente_iban",      "Es. IT60 X054 2811 1010 0000 0123 456")
        field("Email",             "emittente_email",     "Es. studio@esempio.it")
        field("Telefono",          "emittente_telefono",  "Es. +39 02 1234567")

        # ── Logo ───────────────────────────────────────────────────
        section("🖼  Logo Aziendale")
        logo_row = ctk.CTkFrame(scroll, fg_color="transparent")
        logo_row.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(logo_row, text="File logo", width=160,
                      font=ctk.CTkFont(size=11), anchor="w").pack(side="left")
        self.logo_entry = ctk.CTkEntry(logo_row, width=280, height=32,
                                        corner_radius=8, state="disabled")
        self.logo_entry.pack(side="left", padx=(0, 8))
        ctk.CTkButton(logo_row, text="Sfoglia…", width=90, height=32,
                       command=self._browse_logo).pack(side="left")

        # ── Default fattura ────────────────────────────────────────
        section("📄  Default Fattura")

        row_def = ctk.CTkFrame(scroll, fg_color="transparent")
        row_def.pack(fill="x", padx=16, pady=4)

        for label, key, values, default_val in [
            ("ENPAP %",   "enpap_percentuale", ["0", "2", "4"],           "2"),
            ("Bollo €",   "bollo_importo",     ["0", "2.00", "16.00"],    "2.00"),
            ("IVA %",     "iva_percentuale",   ["0", "4", "10", "22"],    "0"),
        ]:
            f = ctk.CTkFrame(row_def, fg_color="transparent")
            f.pack(side="left", padx=(0, 20))
            ctk.CTkLabel(f, text=label, font=ctk.CTkFont(size=11)).pack(anchor="w")
            om = ctk.CTkOptionMenu(f, width=100, values=values)
            om.set(default_val)
            om.pack()
            self._entries[key] = om  # type: ignore

        metodo_row = ctk.CTkFrame(scroll, fg_color="transparent")
        metodo_row.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(metodo_row, text="Metodo pagamento default",
                      width=220, font=ctk.CTkFont(size=11),
                      anchor="w").pack(side="left")
        self._metodo_menu = ctk.CTkOptionMenu(
            metodo_row, width=200,
            values=["Bonifico bancario", "Contanti", "Assegno",
                     "Carte di credito/debito", "PayPal"]
        )
        self._metodo_menu.pack(side="left")

        # ── OpenAI ────────────────────────────────────────────────
        section("🤖  OpenAI API")
        ctk.CTkLabel(scroll,
                      text="Inserisci la tua API key OpenAI per abilitare le funzioni AI.\n"
                           "Ottienila su: platform.openai.com/api-keys",
                      font=ctk.CTkFont(size=11),
                      text_color=("gray50", "gray60"),
                      justify="left").pack(anchor="w", padx=16, pady=(0, 4))

        api_row = ctk.CTkFrame(scroll, fg_color="transparent")
        api_row.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(api_row, text="API Key", width=160,
                      font=ctk.CTkFont(size=11), anchor="w").pack(side="left")
        self._api_key_entry = ctk.CTkEntry(
            api_row, placeholder_text="sk-...", width=380,
            height=32, corner_radius=8, show="•"
        )
        self._api_key_entry.pack(side="left")
        self._entries["openai_api_key"] = self._api_key_entry

        # Mostra/nascondi key
        self._show_key = False
        ctk.CTkButton(api_row, text="👁", width=36, height=32,
                       fg_color="transparent",
                       command=self._toggle_key_visibility).pack(side="left", padx=4)

        # ── Buttons ────────────────────────────────────────────────
        btn_row = ctk.CTkFrame(self, fg_color=("gray88", "gray20"),
                                height=60, corner_radius=0)
        btn_row.grid(row=1, column=0, sticky="sew")
        btn_row.grid_propagate(False)

        ctk.CTkButton(btn_row, text="💾  Salva", width=140, height=40,
                       font=ctk.CTkFont(size=14, weight="bold"),
                       command=self._save).pack(side="right", padx=12, pady=10)

        ctk.CTkButton(btn_row, text="Annulla", width=100, height=40,
                       fg_color="transparent", border_width=1,
                       command=self.destroy).pack(side="right", pady=10)

    # ── Load / Save ────────────────────────────────────────────────────
    def _load(self):
        sett = self.db.get_all_settings()

        for key, widget in self._entries.items():
            val = sett.get(key, "")
            if isinstance(widget, ctk.CTkOptionMenu):
                try:
                    widget.set(val)
                except Exception:
                    pass
            else:
                widget.delete(0, "end")
                if key == "openai_api_key":
                    widget.insert(0, val)
                else:
                    widget.insert(0, val)

        self._metodo_menu.set(
            sett.get("metodo_pagamento_default", "Bonifico bancario")
        )

        logo = sett.get("logo_path", "")
        if logo:
            self.logo_entry.configure(state="normal")
            self.logo_entry.delete(0, "end")
            self.logo_entry.insert(0, logo)
            self.logo_entry.configure(state="disabled")

    def _save(self):
        sett: dict[str, str] = {}

        for key, widget in self._entries.items():
            if isinstance(widget, ctk.CTkOptionMenu):
                sett[key] = widget.get()
            else:
                sett[key] = widget.get().strip()

        sett["metodo_pagamento_default"] = self._metodo_menu.get()

        logo = self.logo_entry.get()
        if logo:
            sett["logo_path"] = logo

        if not sett.get("emittente_nome"):
            messagebox.showwarning("Campo obbligatorio", "Inserisci il nome dell'emittente.")
            return

        self.db.save_all_settings(sett)
        messagebox.showinfo("Salvato", "Impostazioni salvate con successo.")
        self.destroy()

    def _browse_logo(self):
        path = filedialog.askopenfilename(
            title="Seleziona logo",
            filetypes=[("Immagini", "*.png *.jpg *.jpeg *.gif *.bmp"), ("Tutti", "*.*")]
        )
        if path:
            self.logo_entry.configure(state="normal")
            self.logo_entry.delete(0, "end")
            self.logo_entry.insert(0, path)
            self.logo_entry.configure(state="disabled")

    def _toggle_key_visibility(self):
        self._show_key = not self._show_key
        self._api_key_entry.configure(show="" if self._show_key else "•")
