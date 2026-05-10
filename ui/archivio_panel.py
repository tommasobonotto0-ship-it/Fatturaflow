"""Pannello archivio fatture con ricerca e filtri."""

from __future__ import annotations
import os
import subprocess
from datetime import datetime
from tkinter import messagebox
from typing import Callable

import customtkinter as ctk


STATO_COLORS = {
    "Pagata":                ("#27ae60", "#1e8449"),
    "In attesa":             ("#f39c12", "#d68910"),
    "Parzialmente pagata":   ("#2980b9", "#1f618d"),
    "Scaduta":               ("#e74c3c", "#c0392b"),
    "Annullata":             ("gray50",  "gray40"),
}


class FatturaRow(ctk.CTkFrame):
    """Una riga nell'archivio fatture."""

    def __init__(self, parent, fattura: dict, on_edit: Callable,
                 on_delete: Callable, on_open_pdf: Callable,
                 on_duplicate: Callable, on_stato: Callable, **kw):
        super().__init__(parent, fg_color=("white", "gray22"),
                          corner_radius=8, **kw)
        self.fattura = fattura
        self._build(on_edit, on_delete, on_open_pdf, on_duplicate, on_stato)

    def _build(self, on_edit, on_delete, on_open_pdf, on_duplicate, on_stato):
        f = self.fattura
        tot = f.get("totale", 0)
        stato = f.get("stato_pagamento", "In attesa")
        colors = STATO_COLORS.get(stato, ("gray50", "gray40"))

        # N. fattura
        ctk.CTkLabel(self, text=f"#{f.get('numero', '')}/{f.get('anno', '')}",
                      font=ctk.CTkFont(size=12, weight="bold"),
                      width=80, anchor="w",
                      text_color=("#1a3a5c", "#7ab3d6")).pack(side="left", padx=(12, 4))

        # Cliente
        ctk.CTkLabel(self, text=f.get("cliente_nome", "—"),
                      font=ctk.CTkFont(size=12),
                      width=170, anchor="w").pack(side="left", padx=4)

        # Data
        ctk.CTkLabel(self, text=f.get("data", ""),
                      font=ctk.CTkFont(size=11),
                      width=90, anchor="w",
                      text_color=("gray50", "gray60")).pack(side="left", padx=4)

        # Importo
        ctk.CTkLabel(self,
                      text=f"€ {tot:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
                      font=ctk.CTkFont(size=12, weight="bold"),
                      width=90, anchor="e").pack(side="left", padx=4)

        # Stato badge
        stato_btn = ctk.CTkButton(
            self, text=stato, width=120, height=26,
            fg_color=colors, hover_color=colors,
            font=ctk.CTkFont(size=10), corner_radius=12,
            command=lambda: on_stato(self.fattura["id"])
        )
        stato_btn.pack(side="left", padx=6)

        # Action buttons
        for icon, tip, cmd in [
            ("✏️", "Modifica",    lambda: on_edit(f["id"])),
            ("📄", "Apri PDF",   lambda: on_open_pdf(f)),
            ("📋", "Duplica",    lambda: on_duplicate(f["id"])),
            ("🗑", "Elimina",    lambda: on_delete(f["id"])),
        ]:
            ctk.CTkButton(
                self, text=icon, width=32, height=28,
                fg_color="transparent", hover_color=("gray85", "gray30"),
                font=ctk.CTkFont(size=14), corner_radius=6,
                command=cmd
            ).pack(side="right", padx=2)


class ArchivioPanel(ctk.CTkFrame):
    def __init__(self, parent, db, on_edit: Callable, on_new: Callable):
        super().__init__(parent, corner_radius=0,
                          fg_color=("gray93", "gray13"))
        self.db = db
        self.on_edit = on_edit
        self.on_new  = on_new
        self._rows: list[FatturaRow] = []
        self._build()

    def _build(self):
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=0)
        self.grid_rowconfigure(2, weight=0)
        self.grid_rowconfigure(3, weight=1)
        self.grid_rowconfigure(4, weight=0)
        self.grid_columnconfigure(0, weight=1)

        # ── Barra ricerca ─────────────────────────────────────────────
        search_bar = ctk.CTkFrame(self, fg_color="transparent")
        search_bar.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        search_bar.grid_columnconfigure(0, weight=1)

        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *a: self.refresh())
        ctk.CTkEntry(
            search_bar, textvariable=self.search_var,
            placeholder_text="🔍  Cerca per cliente o numero fattura...",
            height=36, corner_radius=18,
            font=ctk.CTkFont(size=13)
        ).grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            search_bar, text="+ Nuova", width=100, height=36,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self.on_new
        ).grid(row=0, column=1)

        # ── Filtri ────────────────────────────────────────────────────
        filter_bar = ctk.CTkFrame(self, fg_color="transparent")
        filter_bar.grid(row=1, column=0, sticky="ew", padx=12, pady=4)

        ctk.CTkLabel(filter_bar, text="Anno:", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 4))
        anni = [str(datetime.now().year + 1 - i) for i in range(6)]
        self.f_anno = ctk.CTkOptionMenu(filter_bar, width=90, height=30,
                                         values=["Tutti"] + anni,
                                         command=lambda _: self.refresh())
        self.f_anno.set("Tutti")
        self.f_anno.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(filter_bar, text="Stato:", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 4))
        self.f_stato = ctk.CTkOptionMenu(
            filter_bar, width=160, height=30,
            values=["Tutti", "In attesa", "Pagata", "Parzialmente pagata",
                     "Scaduta", "Annullata"],
            command=lambda _: self.refresh()
        )
        self.f_stato.set("Tutti")
        self.f_stato.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(filter_bar, text="Pagamento:", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 4))
        self.f_metodo = ctk.CTkOptionMenu(
            filter_bar, width=180, height=30,
            values=["Tutti", "Bonifico bancario", "Contanti", "Assegno",
                     "Carte di credito/debito", "PayPal"],
            command=lambda _: self.refresh()
        )
        self.f_metodo.set("Tutti")
        self.f_metodo.pack(side="left")

        # ── Header tabella (row 2) ────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color=("gray82", "gray25"),
                            corner_radius=6, height=32)
        hdr.grid(row=2, column=0, sticky="ew", padx=12, pady=(4, 2))
        hdr.grid_propagate(False)
        for text, w in [("#", 80), ("Cliente", 170), ("Data", 90),
                         ("Importo", 90), ("Stato", 120), ("", 160)]:
            ctk.CTkLabel(hdr, text=text, width=w,
                          font=ctk.CTkFont(size=11, weight="bold"),
                          text_color=("gray40", "gray70"),
                          anchor="w").pack(side="left", padx=4)

        # ── Lista scrollabile (row 3 — espandibile) ───────────────────
        self.list_frame = ctk.CTkScrollableFrame(
            self, corner_radius=0,
            fg_color=("gray93", "gray13")
        )
        self.list_frame.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 4))
        self.list_frame.grid_columnconfigure(0, weight=1)

        # ── Footer conteggio (row 4) ──────────────────────────────────
        self.footer_lbl = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=11),
            text_color=("gray50", "gray60")
        )
        self.footer_lbl.grid(row=4, column=0, pady=4)

    # ── Dati ──────────────────────────────────────────────────────────
    def refresh(self):
        filters: dict = {}
        q = self.search_var.get().strip()
        if q:
            filters["search"] = q
        anno = self.f_anno.get()
        if anno != "Tutti":
            filters["anno"] = int(anno)
        stato = self.f_stato.get()
        if stato != "Tutti":
            filters["stato_pagamento"] = stato
        metodo = self.f_metodo.get()
        if metodo != "Tutti":
            filters["metodo_pagamento"] = metodo

        fatture = self.db.list_fatture(filters)

        for w in self._rows:
            w.destroy()
        self._rows.clear()

        for f in fatture:
            row = FatturaRow(
                self.list_frame, f,
                on_edit=self.on_edit,
                on_delete=self._delete,
                on_open_pdf=self._open_pdf,
                on_duplicate=self._duplicate,
                on_stato=self._change_stato,
            )
            row.pack(fill="x", pady=3)
            self._rows.append(row)

        tot_importo = sum(f.get("totale", 0) for f in fatture)
        self.footer_lbl.configure(
            text=f"{len(fatture)} fatture  |  Totale: "
                  f"€ {tot_importo:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        )

    def _delete(self, fid: int):
        if messagebox.askyesno("Elimina", "Eliminare definitivamente questa fattura?"):
            self.db.delete_fattura(fid)
            self.refresh()

    def _open_pdf(self, f: dict):
        path = f.get("pdf_path", "")
        if path and os.path.exists(path):
            subprocess.run(["open", path])
        else:
            messagebox.showinfo("PDF", "PDF non trovato. Genera il PDF prima di aprirlo.")

    def _duplicate(self, fid: int):
        data = self.db.get_fattura(fid)
        if not data:
            return
        anno  = datetime.now().year
        data["id"]              = None
        data["numero"]          = self.db.get_next_numero(anno)
        data["anno"]            = anno
        data["data"]            = datetime.now().strftime("%d/%m/%Y")
        data["stato_pagamento"] = "In attesa"
        data["pdf_path"]        = ""
        self.db.save_fattura(data)
        self.refresh()
        messagebox.showinfo("Duplicata", "Fattura duplicata con successo.")

    def _change_stato(self, fid: int):
        stati = ["In attesa", "Pagata", "Parzialmente pagata", "Scaduta", "Annullata"]
        dialog = ctk.CTkInputDialog(
            text="Nuovo stato pagamento:\n" + "\n".join(f"  {s}" for s in stati),
            title="Cambia Stato"
        )
        val = dialog.get_input()
        if val and val in stati:
            self.db.update_stato(fid, val)
            self.refresh()
