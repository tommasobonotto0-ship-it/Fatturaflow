"""Dashboard statistiche con grafici matplotlib."""

from __future__ import annotations
from datetime import datetime

import customtkinter as ctk
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


MESI = ["Gen", "Feb", "Mar", "Apr", "Mag", "Giu",
        "Lug", "Ago", "Set", "Ott", "Nov", "Dic"]


def _kpi_card(parent, title: str, value: str, icon: str = "",
               color: str = "#2d6a9f"):
    frame = ctk.CTkFrame(parent, corner_radius=12,
                          fg_color=("white", "gray20"), width=180, height=90)
    frame.pack_propagate(False)
    ctk.CTkLabel(frame, text=icon + " " + title,
                  font=ctk.CTkFont(size=11),
                  text_color=("gray50", "gray60")).pack(padx=12, pady=(12, 2))
    lbl = ctk.CTkLabel(frame, text=value,
                        font=ctk.CTkFont(size=18, weight="bold"),
                        text_color=(color, color))
    lbl.pack(padx=12, pady=(0, 10))
    return lbl


class StatistichePanel(ctk.CTkFrame):
    def __init__(self, parent, db):
        super().__init__(parent, corner_radius=0,
                          fg_color=("gray93", "gray13"))
        self.db = db
        self.anno = datetime.now().year
        self._kpi_labels: dict = {}
        self._chart_canvas = None
        self._build()

    def _build(self):
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Top bar con selettore anno ──────────────────────────────
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(top, text="📊  Dashboard Statistiche",
                      font=ctk.CTkFont(size=16, weight="bold"),
                      text_color=("#1a3a5c", "#7ab3d6")).grid(row=0, column=0, sticky="w")

        anno_frame = ctk.CTkFrame(top, fg_color="transparent")
        anno_frame.grid(row=0, column=1)
        ctk.CTkLabel(anno_frame, text="Anno:", font=ctk.CTkFont(size=12)).pack(side="left", padx=4)
        anni = [str(datetime.now().year - i) for i in range(6)]
        self.anno_menu = ctk.CTkOptionMenu(
            anno_frame, width=100, values=anni,
            command=self._on_anno_change
        )
        self.anno_menu.set(str(self.anno))
        self.anno_menu.pack(side="left")

        ctk.CTkButton(
            anno_frame, text="↻ Aggiorna", width=100,
            command=self.refresh, font=ctk.CTkFont(size=12)
        ).pack(side="left", padx=8)

        # ── KPI cards ──────────────────────────────────────────────
        kpi_frame = ctk.CTkFrame(self, fg_color="transparent")
        kpi_frame.grid(row=1, column=0, sticky="ew", padx=16, pady=8)

        kpi_defs = [
            ("fatturato_anno",    "Fatturato Anno",    "💰",  "#27ae60"),
            ("num_fatture",       "N. Fatture",        "📄",  "#2d6a9f"),
            ("media_fattura",     "Media Fattura",     "📈",  "#8e44ad"),
            ("non_pagate",        "Non Pagate",        "⏳",  "#e74c3c"),
            ("iva_totale",        "IVA Totale",        "🏛",  "#f39c12"),
            ("top_cliente",       "Top Cliente",       "⭐",  "#16a085"),
        ]

        for key, title, icon, color in kpi_defs:
            card = ctk.CTkFrame(kpi_frame, corner_radius=12,
                                 fg_color=("white", "gray20"), width=168, height=88)
            card.pack(side="left", padx=6, pady=4)
            card.pack_propagate(False)
            ctk.CTkLabel(card, text=f"{icon}  {title}",
                          font=ctk.CTkFont(size=10),
                          text_color=("gray50", "gray60")).pack(padx=10, pady=(10, 2))
            lbl = ctk.CTkLabel(card, text="—",
                                font=ctk.CTkFont(size=16, weight="bold"),
                                text_color=(color, color))
            lbl.pack(padx=10, pady=(0, 8))
            self._kpi_labels[key] = lbl

        # ── Scrollable area con grafici e tabelle ───────────────────
        self.scroll = ctk.CTkScrollableFrame(
            self, corner_radius=0, fg_color=("gray93", "gray13")
        )
        self.scroll.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 8))
        self.scroll.grid_columnconfigure(0, weight=1)

        # Placeholder grafico
        self.chart_frame = ctk.CTkFrame(self.scroll, corner_radius=12,
                                          fg_color=("white", "gray20"), height=280)
        self.chart_frame.pack(fill="x", pady=(4, 8))

        # Tabella top clienti
        self.clienti_frame = ctk.CTkFrame(self.scroll, corner_radius=12,
                                           fg_color=("white", "gray20"))
        self.clienti_frame.pack(fill="x", pady=4)
        ctk.CTkLabel(self.clienti_frame, text="⭐  Top 5 Clienti",
                      font=ctk.CTkFont(size=13, weight="bold"),
                      text_color=("#1a3a5c", "#7ab3d6")).pack(anchor="w", padx=16, pady=(12, 4))
        self.clienti_inner = ctk.CTkFrame(self.clienti_frame, fg_color="transparent")
        self.clienti_inner.pack(fill="x", padx=12, pady=(0, 12))

    # ── Dati ──────────────────────────────────────────────────────────
    def _on_anno_change(self, val: str):
        try:
            self.anno = int(val)
        except ValueError:
            pass
        self.refresh()

    def refresh(self):
        stats = self.db.get_statistics(self.anno)
        self._update_kpis(stats)
        self._update_chart(stats)
        self._update_clienti(stats)

    def _fmt(self, v: float) -> str:
        return f"€ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    def _update_kpis(self, stats: dict):
        self._kpi_labels["fatturato_anno"].configure(
            text=self._fmt(stats.get("fatturato_anno", 0))
        )
        self._kpi_labels["num_fatture"].configure(
            text=str(stats.get("num_fatture", 0))
        )
        self._kpi_labels["media_fattura"].configure(
            text=self._fmt(stats.get("media_fattura", 0))
        )
        np_count = stats.get("non_pagate_count", 0)
        np_tot   = stats.get("non_pagate_total", 0)
        self._kpi_labels["non_pagate"].configure(
            text=f"{np_count} ({self._fmt(np_tot)})"
        )
        self._kpi_labels["iva_totale"].configure(
            text=self._fmt(stats.get("iva_totale", 0))
        )
        top = stats.get("top_clienti", [])
        top_nome = top[0]["cliente_nome"] if top else "—"
        if len(top_nome) > 18:
            top_nome = top_nome[:16] + "…"
        self._kpi_labels["top_cliente"].configure(text=top_nome)

    def _update_chart(self, stats: dict):
        # Rimuovi il vecchio canvas se esiste
        for w in self.chart_frame.winfo_children():
            w.destroy()

        mensile = stats.get("mensile", {})
        valori = [mensile.get(m + 1, {}).get("total", 0) for m in range(12)]

        is_dark = ctk.get_appearance_mode() == "Dark"
        bg      = "#2b2b2b" if is_dark else "#ffffff"
        fg      = "#cccccc" if is_dark else "#333333"
        bar_col = "#2d6a9f"

        fig = Figure(figsize=(7, 2.8), dpi=100, facecolor=bg)
        ax  = fig.add_subplot(111, facecolor=bg)

        bars = ax.bar(MESI, valori, color=bar_col, width=0.6,
                       edgecolor="none", zorder=2)

        # Gradient-like: highlight max bar
        if any(v > 0 for v in valori):
            max_i = valori.index(max(valori))
            bars[max_i].set_color("#f39c12")

        ax.set_title(f"Fatturato Mensile {self.anno}", color=fg, fontsize=11, pad=8)
        ax.set_ylabel("Euro (€)", color=fg, fontsize=9)
        ax.tick_params(colors=fg, labelsize=8)
        ax.spines[:].set_visible(False)
        ax.yaxis.grid(True, color=fg, alpha=0.2, zorder=1)
        ax.set_axisbelow(True)

        for bar, val in zip(bars, valori):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + max(valori) * 0.01,
                         f"€{val:,.0f}", ha="center", va="bottom",
                         fontsize=7, color=fg)

        fig.tight_layout(pad=1.2)

        canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=8)

    def _update_clienti(self, stats: dict):
        for w in self.clienti_inner.winfo_children():
            w.destroy()

        top = stats.get("top_clienti", [])
        if not top:
            ctk.CTkLabel(self.clienti_inner, text="Nessun dato disponibile.",
                          text_color=("gray50", "gray60")).pack()
            return

        max_tot = top[0]["total"] if top else 1

        for i, c in enumerate(top):
            row = ctk.CTkFrame(self.clienti_inner, fg_color="transparent")
            row.pack(fill="x", pady=3)

            ctk.CTkLabel(row, text=f"{i+1}.", width=22,
                          font=ctk.CTkFont(size=11, weight="bold"),
                          text_color=("#2d6a9f", "#7ab3d6")).pack(side="left")
            ctk.CTkLabel(row, text=c.get("cliente_nome", "—"),
                          font=ctk.CTkFont(size=11), width=200,
                          anchor="w").pack(side="left", padx=4)

            # Progress bar
            pct = c["total"] / max_tot if max_tot else 0
            bar_bg = ctk.CTkFrame(row, fg_color=("gray88", "gray35"),
                                   height=8, corner_radius=4, width=120)
            bar_bg.pack(side="left", padx=8)
            bar_bg.pack_propagate(False)
            bar_fill = ctk.CTkFrame(bar_bg,
                                     fg_color=("#2d6a9f", "#2d6a9f"),
                                     height=8, corner_radius=4,
                                     width=max(4, int(120 * pct)))
            bar_fill.place(x=0, y=0)

            ctk.CTkLabel(row, text=self._fmt(c["total"]),
                          font=ctk.CTkFont(size=11, weight="bold"),
                          text_color=("#27ae60", "#1e8449")).pack(side="left", padx=8)
            ctk.CTkLabel(row, text=f"{c.get('cnt', 0)} fatt.",
                          font=ctk.CTkFont(size=10),
                          text_color=("gray50", "gray60")).pack(side="left")
