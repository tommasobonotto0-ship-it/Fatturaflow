"""Form di creazione e modifica fattura."""

from __future__ import annotations
import os
import subprocess
import tkinter as tk
from datetime import datetime
from tkinter import messagebox, filedialog
from typing import Callable, Optional

import customtkinter as ctk

from models.fattura import Fattura, RigaFattura
from pdf.pdf_generator import genera_pdf, get_pdf_path


# ── Helpers ───────────────────────────────────────────────────────────────────

def _label(parent, text, size=12, bold=False, color=None):
    font = ctk.CTkFont(size=size, weight="bold" if bold else "normal")
    kw = {"font": font}
    if color:
        kw["text_color"] = color
    return ctk.CTkLabel(parent, text=text, **kw)


def _entry(parent, placeholder="", width=200):
    return ctk.CTkEntry(parent, placeholder_text=placeholder,
                         width=width, height=34, corner_radius=8)


def _section_header(parent, title: str):
    frame = ctk.CTkFrame(parent, fg_color=("gray88", "gray22"),
                          corner_radius=6, height=32)
    frame.pack(fill="x", pady=(12, 4))
    frame.pack_propagate(False)
    ctk.CTkLabel(frame, text=title,
                  font=ctk.CTkFont(size=12, weight="bold"),
                  text_color=("#1a3a5c", "#7ab3d6")).pack(side="left", padx=12, pady=6)


# ── Row widget per ogni servizio/prodotto ─────────────────────────────────────

class RigaWidget(ctk.CTkFrame):
    def __init__(self, parent, on_remove: Callable, on_change: Callable, **kw):
        super().__init__(parent, fg_color=("gray95", "gray20"),
                          corner_radius=8, **kw)
        self.on_remove = on_remove
        self.on_change = on_change
        self._build()

    def _build(self):
        self.desc = ctk.CTkEntry(self, placeholder_text="Descrizione servizio...",
                                  width=270, height=32, corner_radius=6)
        self.desc.grid(row=0, column=0, padx=(8, 4), pady=6)

        self.qty = ctk.CTkEntry(self, placeholder_text="Qtà", width=60,
                                 height=32, corner_radius=6)
        self.qty.grid(row=0, column=1, padx=4, pady=6)
        self.qty.insert(0, "1")

        self.price = ctk.CTkEntry(self, placeholder_text="Prezzo", width=90,
                                   height=32, corner_radius=6)
        self.price.grid(row=0, column=2, padx=4, pady=6)

        self.total_lbl = ctk.CTkLabel(self, text="€ 0,00", width=80,
                                       font=ctk.CTkFont(size=12, weight="bold"),
                                       text_color=("#2d6a9f", "#7ab3d6"),
                                       anchor="e")
        self.total_lbl.grid(row=0, column=3, padx=4, pady=6)

        ctk.CTkButton(self, text="✕", width=30, height=30, fg_color="#e74c3c",
                       hover_color="#c0392b", corner_radius=6,
                       font=ctk.CTkFont(size=11),
                       command=self.on_remove).grid(row=0, column=4, padx=(4, 8))

        for w in (self.desc, self.qty, self.price):
            w.bind("<KeyRelease>", lambda e: self.on_change())

    def get_data(self) -> dict:
        try:
            qty = float(self.qty.get() or "1")
        except ValueError:
            qty = 1.0
        try:
            price = float(self.price.get() or "0")
        except ValueError:
            price = 0.0
        total = round(qty * price, 2)
        return {
            "descrizione": self.desc.get(),
            "quantita": qty,
            "prezzo_unitario": price,
            "totale": total,
        }

    def set_data(self, data: dict):
        self.desc.delete(0, tk.END)
        self.desc.insert(0, data.get("descrizione", ""))
        self.qty.delete(0, tk.END)
        self.qty.insert(0, str(data.get("quantita", 1)))
        self.price.delete(0, tk.END)
        self.price.insert(0, str(data.get("prezzo_unitario", 0)))
        tot = data.get("totale", 0)
        self.total_lbl.configure(text=f"€ {tot:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

    def update_total(self):
        d = self.get_data()
        tot = d["totale"]
        self.total_lbl.configure(
            text=f"€ {tot:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        )


# ── Pannello principale del form ──────────────────────────────────────────────

class FatturaForm(ctk.CTkFrame):
    def __init__(self, parent, db, pdf_dir: str, assets_dir: str,
                 on_saved: Optional[Callable] = None):
        super().__init__(parent, corner_radius=0,
                          fg_color=("gray97", "gray17"))
        self.db = db
        self.pdf_dir = pdf_dir
        self.assets_dir = assets_dir
        self.on_saved = on_saved
        self.current_id: Optional[int] = None
        self.riga_widgets: list[RigaWidget] = []

        self._build()
        self.reset()

    # ── Build ──────────────────────────────────────────────────────────
    def _build(self):
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.grid_columnconfigure(0, weight=1)

        # Title bar (row 0 — fixed height)
        title_bar = ctk.CTkFrame(self, height=44, corner_radius=0,
                                   fg_color=("gray88", "gray20"))
        title_bar.grid(row=0, column=0, sticky="ew")
        title_bar.grid_propagate(False)
        title_bar.grid_columnconfigure(0, weight=1)

        self.form_title = ctk.CTkLabel(
            title_bar, text="Nuova Fattura",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#1a3a5c", "#7ab3d6")
        )
        self.form_title.grid(row=0, column=0, padx=16, pady=10, sticky="w")

        # Scroll area (row 1 — expands)
        self.scroll = ctk.CTkScrollableFrame(
            self, corner_radius=0,
            fg_color=("gray97", "gray17")
        )
        self.scroll.grid(row=1, column=0, sticky="nsew")
        self.scroll.grid_columnconfigure(0, weight=1)

        inner = self.scroll
        pad = {"padx": 16, "pady": (0, 4)}

        # ── Sezione Cliente ──────────────────────────────────────────
        _section_header(inner, "👤  Dati Cliente")

        row = ctk.CTkFrame(inner, fg_color="transparent")
        row.pack(fill="x", **pad)
        _label(row, "Nome / Ragione Sociale *", size=11).grid(row=0, column=0, sticky="w")
        _label(row, "Codice Fiscale", size=11).grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.cliente_nome = ctk.CTkEntry(row, placeholder_text="Es. Mario Rossi",
                                          width=260, height=34, corner_radius=8)
        self.cliente_nome.grid(row=1, column=0, sticky="w")
        self.cliente_cf = ctk.CTkEntry(row, placeholder_text="Codice fiscale",
                                        width=180, height=34, corner_radius=8)
        self.cliente_cf.grid(row=1, column=1, sticky="w", padx=(12, 0))

        row2 = ctk.CTkFrame(inner, fg_color="transparent")
        row2.pack(fill="x", **pad)
        _label(row2, "Partita IVA", size=11).grid(row=0, column=0, sticky="w")
        _label(row2, "Indirizzo completo", size=11).grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.cliente_piva = ctk.CTkEntry(row2, placeholder_text="P.IVA (se azienda)",
                                          width=180, height=34, corner_radius=8)
        self.cliente_piva.grid(row=1, column=0, sticky="w")
        self.cliente_indirizzo = ctk.CTkEntry(row2, placeholder_text="Via, CAP, Città",
                                               width=280, height=34, corner_radius=8)
        self.cliente_indirizzo.grid(row=1, column=1, sticky="w", padx=(12, 0))

        # Autocomplete suggerimenti clienti
        self.cliente_nome.bind("<KeyRelease>", self._on_cliente_type)
        self._autocomplete_popup: Optional[tk.Toplevel] = None

        # ── Sezione Fattura ──────────────────────────────────────────
        _section_header(inner, "📄  Dati Fattura")

        row3 = ctk.CTkFrame(inner, fg_color="transparent")
        row3.pack(fill="x", **pad)
        _label(row3, "N. Fattura", size=11).grid(row=0, column=0, sticky="w")
        _label(row3, "Anno", size=11).grid(row=0, column=1, sticky="w", padx=(12, 0))
        _label(row3, "Data *", size=11).grid(row=0, column=2, sticky="w", padx=(12, 0))

        self.numero = ctk.CTkEntry(row3, width=80, height=34, corner_radius=8)
        self.numero.grid(row=1, column=0, sticky="w")
        self.anno = ctk.CTkEntry(row3, width=80, height=34, corner_radius=8)
        self.anno.grid(row=1, column=1, sticky="w", padx=(12, 0))
        self.data = ctk.CTkEntry(row3, placeholder_text="GG/MM/AAAA",
                                  width=130, height=34, corner_radius=8)
        self.data.grid(row=1, column=2, sticky="w", padx=(12, 0))

        # ── Sezione Servizi ──────────────────────────────────────────
        _section_header(inner, "📋  Servizi / Prodotti")

        # Header colonne
        hdr = ctk.CTkFrame(inner, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=(0, 2))
        for text, w in [("Descrizione", 270), ("Qtà", 60), ("Prezzo unit.", 90),
                         ("Totale", 80), ("", 40)]:
            ctk.CTkLabel(hdr, text=text, width=w,
                          font=ctk.CTkFont(size=10),
                          text_color=("gray50", "gray60"),
                          anchor="w").pack(side="left", padx=4)

        self.righe_frame = ctk.CTkFrame(inner, fg_color="transparent")
        self.righe_frame.pack(fill="x", padx=12, pady=2)

        ctk.CTkButton(
            inner, text="+ Aggiungi riga", height=32, width=180,
            fg_color="transparent", border_width=1,
            font=ctk.CTkFont(size=12),
            command=self._add_riga
        ).pack(anchor="w", padx=16, pady=6)

        # ── Sezione Calcoli ──────────────────────────────────────────
        _section_header(inner, "🧮  Riepilogo Importi")

        calc_frame = ctk.CTkFrame(inner, fg_color=("gray92", "gray22"),
                                   corner_radius=10)
        calc_frame.pack(fill="x", padx=16, pady=4)

        def _calc_row(label, strvar, editable=False, accent=False):
            f = ctk.CTkFrame(calc_frame, fg_color="transparent")
            f.pack(fill="x", padx=12, pady=3)
            color = ("#2d6a9f", "#7ab3d6") if accent else None
            kw = {"text_color": color} if color else {}
            ctk.CTkLabel(f, text=label,
                          font=ctk.CTkFont(size=12, weight="bold" if accent else "normal"),
                          anchor="w", **kw).pack(side="left")
            if editable:
                e = ctk.CTkEntry(f, textvariable=strvar, width=90, height=28,
                                  corner_radius=6)
                e.pack(side="right")
                return e
            else:
                ctk.CTkLabel(f, textvariable=strvar,
                              font=ctk.CTkFont(size=12, weight="bold" if accent else "normal"),
                              anchor="e", **kw).pack(side="right")

        self.v_subtotale  = tk.StringVar(value="€ 0,00")
        self.v_iva_perc   = tk.StringVar(value="0")
        self.v_iva        = tk.StringVar(value="€ 0,00")
        self.v_enpap_perc = tk.StringVar(value="2")
        self.v_enpap      = tk.StringVar(value="€ 0,00")
        self.v_bollo      = tk.StringVar(value="0.00")
        self.v_totale     = tk.StringVar(value="€ 0,00")

        _calc_row("Subtotale", self.v_subtotale)

        f_iva = ctk.CTkFrame(calc_frame, fg_color="transparent")
        f_iva.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(f_iva, text="IVA %", font=ctk.CTkFont(size=12),
                      anchor="w").pack(side="left")
        self.e_iva_perc = ctk.CTkEntry(f_iva, textvariable=self.v_iva_perc,
                                        width=55, height=28, corner_radius=6)
        self.e_iva_perc.pack(side="left", padx=8)
        ctk.CTkLabel(f_iva, textvariable=self.v_iva,
                      font=ctk.CTkFont(size=12), anchor="e").pack(side="right")
        self.v_iva_perc.trace_add("write", lambda *a: self._calc_totals())

        f_enpap = ctk.CTkFrame(calc_frame, fg_color="transparent")
        f_enpap.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(f_enpap, text="ENPAP %", font=ctk.CTkFont(size=12),
                      anchor="w").pack(side="left")
        self.e_enpap_perc = ctk.CTkEntry(f_enpap, textvariable=self.v_enpap_perc,
                                          width=55, height=28, corner_radius=6)
        self.e_enpap_perc.pack(side="left", padx=8)
        ctk.CTkLabel(f_enpap, textvariable=self.v_enpap,
                      font=ctk.CTkFont(size=12), anchor="e").pack(side="right")
        self.v_enpap_perc.trace_add("write", lambda *a: self._calc_totals())

        f_bollo = ctk.CTkFrame(calc_frame, fg_color="transparent")
        f_bollo.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(f_bollo, text="Marca da bollo €", font=ctk.CTkFont(size=12),
                      anchor="w").pack(side="left")
        self.e_bollo = ctk.CTkEntry(f_bollo, textvariable=self.v_bollo,
                                     width=70, height=28, corner_radius=6)
        self.e_bollo.pack(side="left", padx=8)
        self.v_bollo.trace_add("write", lambda *a: self._calc_totals())

        ctk.CTkFrame(calc_frame, height=1,
                      fg_color=("gray75", "gray40")).pack(fill="x", padx=12, pady=4)
        _calc_row("TOTALE FATTURA", self.v_totale, accent=True)

        # ── Sezione Pagamento ────────────────────────────────────────
        _section_header(inner, "💳  Pagamento e Note")

        row4 = ctk.CTkFrame(inner, fg_color="transparent")
        row4.pack(fill="x", **pad)
        _label(row4, "Metodo di pagamento", size=11).grid(row=0, column=0, sticky="w")
        _label(row4, "Stato pagamento", size=11).grid(row=0, column=1, sticky="w", padx=(16, 0))

        self.metodo_pag = ctk.CTkOptionMenu(
            row4, width=220, height=34, corner_radius=8,
            values=["Bonifico bancario", "Contanti", "Assegno",
                     "Carte di credito/debito", "PayPal", "RID/SDD"]
        )
        self.metodo_pag.grid(row=1, column=0, sticky="w")

        self.stato_pag = ctk.CTkOptionMenu(
            row4, width=160, height=34, corner_radius=8,
            values=["In attesa", "Pagata", "Parzialmente pagata",
                     "Scaduta", "Annullata"],
            dynamic_resizing=False
        )
        self.stato_pag.grid(row=1, column=1, sticky="w", padx=(16, 0))

        _label(inner, "Note (opzionali)", size=11).pack(anchor="w", padx=16, pady=(8, 2))
        self.note = ctk.CTkTextbox(inner, height=70, corner_radius=8,
                                    font=ctk.CTkFont(size=12))
        self.note.pack(fill="x", padx=16, pady=(0, 12))

        # ── Action buttons (row 2 — fixed height) ───────────────────
        btn_bar = ctk.CTkFrame(self, height=64, corner_radius=0,
                                fg_color=("gray88", "gray20"))
        btn_bar.grid(row=2, column=0, sticky="ew")
        btn_bar.grid_propagate(False)

        for text, cmd, fg in [
            ("💾  Salva", self._salva, ("#2d6a9f", "#2d6a9f")),
            ("📄  Genera PDF", self._genera_pdf, ("#27ae60", "#1e8449")),
            ("📋  Duplica", self._duplica, ("gray50", "gray40")),
            ("🗑  Nuovo", self.reset, ("gray50", "gray40")),
        ]:
            ctk.CTkButton(
                btn_bar, text=text, height=40, width=140,
                fg_color=fg, hover_color=None,
                font=ctk.CTkFont(size=13, weight="bold"),
                command=cmd
            ).pack(side="left", padx=10, pady=12)

    # ── Righe dinamiche ────────────────────────────────────────────────
    def _add_riga(self, data: Optional[dict] = None):
        def remove():
            w.destroy()
            self.riga_widgets.remove(w)
            self._calc_totals()

        w = RigaWidget(self.righe_frame, on_remove=remove,
                        on_change=self._on_riga_change)
        w.pack(fill="x", pady=3)
        self.riga_widgets.append(w)

        if data:
            w.set_data(data)
        self._calc_totals()

    def _on_riga_change(self):
        for w in self.riga_widgets:
            w.update_total()
        self._calc_totals()

    # ── Calcoli ────────────────────────────────────────────────────────
    def _calc_totals(self):
        subtot = sum(w.get_data()["totale"] for w in self.riga_widgets)

        try:
            iva_p = float(self.v_iva_perc.get() or "0")
        except ValueError:
            iva_p = 0.0
        try:
            enpap_p = float(self.v_enpap_perc.get() or "0")
        except ValueError:
            enpap_p = 0.0
        try:
            bollo = float(self.v_bollo.get() or "0")
        except ValueError:
            bollo = 0.0

        iva_imp   = round(subtot * iva_p / 100, 2)
        enpap_imp = round(subtot * enpap_p / 100, 2)
        totale    = round(subtot + iva_imp + enpap_imp + bollo, 2)

        def fmt(v):
            return f"€ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

        self.v_subtotale.set(fmt(subtot))
        self.v_iva.set(fmt(iva_imp))
        self.v_enpap.set(fmt(enpap_imp))
        self.v_totale.set(fmt(totale))

    def _get_calc_values(self) -> dict:
        subtot = sum(w.get_data()["totale"] for w in self.riga_widgets)
        try:
            iva_p = float(self.v_iva_perc.get() or "0")
        except ValueError:
            iva_p = 0.0
        try:
            enpap_p = float(self.v_enpap_perc.get() or "0")
        except ValueError:
            enpap_p = 0.0
        try:
            bollo = float(self.v_bollo.get() or "0")
        except ValueError:
            bollo = 0.0
        return {
            "subtotale":         subtot,
            "iva_percentuale":   iva_p,
            "iva_importo":       round(subtot * iva_p / 100, 2),
            "enpap_percentuale": enpap_p,
            "enpap_importo":     round(subtot * enpap_p / 100, 2),
            "bollo":             bollo,
            "totale":            round(subtot + round(subtot * iva_p / 100, 2)
                                        + round(subtot * enpap_p / 100, 2) + bollo, 2),
        }

    # ── Raccolta dati form ─────────────────────────────────────────────
    def _collect(self) -> Optional[dict]:
        if not self.cliente_nome.get().strip():
            messagebox.showwarning("Campo obbligatorio", "Inserisci il nome del cliente.")
            return None
        if not self.data.get().strip():
            messagebox.showwarning("Campo obbligatorio", "Inserisci la data della fattura.")
            return None
        if not self.riga_widgets:
            messagebox.showwarning("Nessun servizio", "Aggiungi almeno un servizio o prodotto.")
            return None

        sett = self.db.get_all_settings()
        try:
            numero = int(self.numero.get())
            anno   = int(self.anno.get())
        except ValueError:
            messagebox.showerror("Errore", "Numero fattura e anno devono essere numerici.")
            return None

        data = {
            "id":                self.current_id,
            "numero":            numero,
            "anno":              anno,
            "data":              self.data.get().strip(),
            "cliente_nome":      self.cliente_nome.get().strip(),
            "cliente_cf":        self.cliente_cf.get().strip(),
            "cliente_piva":      self.cliente_piva.get().strip(),
            "cliente_indirizzo": self.cliente_indirizzo.get().strip(),
            "emittente_nome":      sett.get("emittente_nome", ""),
            "emittente_titolo":    sett.get("emittente_titolo", ""),
            "emittente_indirizzo": sett.get("emittente_indirizzo", ""),
            "emittente_citta":     sett.get("emittente_citta", ""),
            "emittente_cf":        sett.get("emittente_cf", ""),
            "emittente_piva":      sett.get("emittente_piva", ""),
            "emittente_iban":      sett.get("emittente_iban", ""),
            "emittente_email":     sett.get("emittente_email", ""),
            "emittente_telefono":  sett.get("emittente_telefono", ""),
            "metodo_pagamento":  self.metodo_pag.get(),
            "stato_pagamento":   self.stato_pag.get(),
            "note":              self.note.get("1.0", "end").strip(),
            "righe":             [w.get_data() for w in self.riga_widgets],
        }
        data.update(self._get_calc_values())
        return data

    # ── Azioni ────────────────────────────────────────────────────────
    def _salva(self):
        data = self._collect()
        if not data:
            return
        fid = self.db.save_fattura(data)
        self.current_id = fid
        messagebox.showinfo("Salvata", f"Fattura N. {data['numero']} salvata con successo.")
        if self.on_saved:
            self.on_saved()

    def _genera_pdf(self):
        data = self._collect()
        if not data:
            return
        fid = self.db.save_fattura(data)
        self.current_id = fid

        sett = self.db.get_all_settings()
        logo = sett.get("logo_path", "")
        out  = get_pdf_path(self.pdf_dir, data["anno"], data["numero"])
        data["emittente_iban"] = sett.get("emittente_iban", "")

        try:
            genera_pdf(data, out, logo_path=logo)
            self.db.update_pdf_path(fid, out)
            if self.on_saved:
                self.on_saved()
            subprocess.run(["open", out])
        except Exception as e:
            messagebox.showerror("Errore PDF", str(e))

    def _duplica(self):
        if not self.current_id:
            messagebox.showinfo("Info", "Prima salva la fattura corrente.")
            return
        data = self.db.get_fattura(self.current_id)
        if not data:
            return
        anno = datetime.now().year
        data["id"] = None
        data["numero"] = self.db.get_next_numero(anno)
        data["anno"]   = anno
        data["data"]   = datetime.now().strftime("%d/%m/%Y")
        data["stato_pagamento"] = "In attesa"
        data["pdf_path"] = ""
        self._fill_form(data)
        self.current_id = None
        self.form_title.configure(text="Nuova Fattura (Duplicata)")

    # ── Load / Reset ──────────────────────────────────────────────────
    def reset(self):
        self.current_id = None
        self.form_title.configure(text="Nuova Fattura")

        anno = datetime.now().year
        num  = self.db.get_next_numero(anno)
        sett = self.db.get_all_settings()

        self._clear_entries()

        self.numero.insert(0, str(num))
        self.anno.insert(0, str(anno))
        self.data.insert(0, datetime.now().strftime("%d/%m/%Y"))
        self.metodo_pag.set(sett.get("metodo_pagamento_default", "Bonifico bancario"))
        self.stato_pag.set("In attesa")

        try:
            self.v_enpap_perc.set(sett.get("enpap_percentuale", "2"))
        except Exception:
            pass
        try:
            self.v_bollo.set(sett.get("bollo_importo", "2.00"))
        except Exception:
            pass
        self.v_iva_perc.set(sett.get("iva_percentuale", "0"))

        # Pulisci righe
        for w in self.riga_widgets:
            w.destroy()
        self.riga_widgets.clear()
        self._add_riga()

    def _clear_entries(self):
        for e in (self.cliente_nome, self.cliente_cf, self.cliente_piva,
                  self.cliente_indirizzo, self.numero, self.anno, self.data):
            e.delete(0, tk.END)
        self.note.delete("1.0", "end")

    def load_fattura(self, fattura_id: int):
        data = self.db.get_fattura(fattura_id)
        if not data:
            messagebox.showerror("Errore", "Fattura non trovata.")
            return
        self._fill_form(data)
        self.current_id = fattura_id
        self.form_title.configure(text=f"Modifica Fattura N. {data['numero']}")

    def _fill_form(self, data: dict):
        self._clear_entries()
        for w in self.riga_widgets:
            w.destroy()
        self.riga_widgets.clear()

        self.numero.insert(0, str(data.get("numero", "")))
        self.anno.insert(0, str(data.get("anno", "")))
        self.data.insert(0, data.get("data", ""))
        self.cliente_nome.insert(0, data.get("cliente_nome", ""))
        self.cliente_cf.insert(0, data.get("cliente_cf", ""))
        self.cliente_piva.insert(0, data.get("cliente_piva", ""))
        self.cliente_indirizzo.insert(0, data.get("cliente_indirizzo", ""))
        self.metodo_pag.set(data.get("metodo_pagamento", "Bonifico bancario"))
        self.stato_pag.set(data.get("stato_pagamento", "In attesa"))
        self.note.insert("1.0", data.get("note", ""))
        self.v_iva_perc.set(str(data.get("iva_percentuale", 0)))
        self.v_enpap_perc.set(str(data.get("enpap_percentuale", 0)))
        self.v_bollo.set(str(data.get("bollo", 0)))

        for r in data.get("righe", []):
            self._add_riga(r)

        if not data.get("righe"):
            self._add_riga()
        self._calc_totals()

    def apply_data(self, data: dict):
        """Applica dati dall'AI al form."""
        if data.get("cliente_nome"):
            self.cliente_nome.delete(0, tk.END)
            self.cliente_nome.insert(0, data["cliente_nome"])
        if data.get("descrizione") and self.riga_widgets:
            self.riga_widgets[0].desc.delete(0, tk.END)
            self.riga_widgets[0].desc.insert(0, data["descrizione"])
        if data.get("quantita"):
            if self.riga_widgets:
                self.riga_widgets[0].qty.delete(0, tk.END)
                self.riga_widgets[0].qty.insert(0, str(data["quantita"]))
        if data.get("prezzo_unitario"):
            if self.riga_widgets:
                self.riga_widgets[0].price.delete(0, tk.END)
                self.riga_widgets[0].price.insert(0, str(data["prezzo_unitario"]))
        if data.get("note"):
            self.note.delete("1.0", "end")
            self.note.insert("1.0", data["note"])
        self._on_riga_change()

    # ── Autocomplete clienti ──────────────────────────────────────────
    def _on_cliente_type(self, event):
        q = self.cliente_nome.get().strip()
        if len(q) < 2:
            self._close_autocomplete()
            return
        clienti = self.db.list_clienti(search=q)
        if not clienti:
            self._close_autocomplete()
            return
        self._show_autocomplete(clienti[:6])

    def _show_autocomplete(self, clienti: list):
        self._close_autocomplete()
        x = self.cliente_nome.winfo_rootx()
        y = self.cliente_nome.winfo_rooty() + self.cliente_nome.winfo_height()

        popup = tk.Toplevel(self)
        popup.wm_overrideredirect(True)
        popup.geometry(f"+{x}+{y}")
        self._autocomplete_popup = popup

        for c in clienti:
            nome = c["nome"]
            btn = tk.Button(
                popup, text=nome, anchor="w", bg="white", fg="black",
                relief="flat", padx=8, pady=4, cursor="hand2",
                command=lambda n=c: self._select_cliente(n, popup)
            )
            btn.pack(fill="x")

    def _select_cliente(self, c: dict, popup):
        self.cliente_nome.delete(0, tk.END)
        self.cliente_nome.insert(0, c.get("nome", ""))
        self.cliente_cf.delete(0, tk.END)
        self.cliente_cf.insert(0, c.get("codice_fiscale", ""))
        self.cliente_piva.delete(0, tk.END)
        self.cliente_piva.insert(0, c.get("partita_iva", ""))
        parts = [c.get("indirizzo", ""), c.get("cap", ""), c.get("citta", "")]
        self.cliente_indirizzo.delete(0, tk.END)
        self.cliente_indirizzo.insert(0, " ".join(p for p in parts if p))
        popup.destroy()
        self._autocomplete_popup = None

    def _close_autocomplete(self):
        if self._autocomplete_popup:
            self._autocomplete_popup.destroy()
            self._autocomplete_popup = None
