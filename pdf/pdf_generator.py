"""Generazione PDF professionale con ReportLab."""

import os
from datetime import datetime
from typing import Dict, Any, List

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Image
)


# ── Palette colori ────────────────────────────────────────────────────────────
DARK_BLUE  = colors.HexColor("#1a3a5c")
MID_BLUE   = colors.HexColor("#2d6a9f")
LIGHT_BLUE = colors.HexColor("#e8f0f8")
ACCENT     = colors.HexColor("#2d6a9f")
GRAY       = colors.HexColor("#555555")
LIGHT_GRAY = colors.HexColor("#f5f5f5")
YELLOW_HL  = colors.HexColor("#fff8dc")
WHITE      = colors.white
BLACK      = colors.black


def _styles():
    base = getSampleStyleSheet()

    def _style(name, parent="Normal", **kw):
        return ParagraphStyle(name, parent=base[parent], **kw)

    return {
        "emittente_nome":  _style("EmNome",  fontName="Helvetica-Bold",  fontSize=13,
                                   textColor=DARK_BLUE, spaceAfter=1),
        "emittente_sub":   _style("EmSub",   fontName="Helvetica",        fontSize=9,
                                   textColor=GRAY,      spaceAfter=1),
        "emittente_field": _style("EmField", fontName="Helvetica",        fontSize=8.5,
                                   textColor=GRAY,      spaceAfter=1),
        "cliente_nome":    _style("ClNome",  fontName="Helvetica-Bold",   fontSize=11,
                                   textColor=DARK_BLUE, spaceAfter=2),
        "cliente_field":   _style("ClField", fontName="Helvetica",        fontSize=9,
                                   textColor=GRAY,      spaceAfter=1),
        "fatt_label":      _style("FLbl",    fontName="Helvetica-Bold",   fontSize=9,
                                   textColor=DARK_BLUE),
        "fatt_value":      _style("FVal",    fontName="Helvetica",        fontSize=9,
                                   textColor=BLACK),
        "table_header":    _style("THead",   fontName="Helvetica-Bold",   fontSize=9,
                                   textColor=WHITE,     alignment=TA_LEFT),
        "table_cell":      _style("TCell",   fontName="Helvetica",        fontSize=9,
                                   textColor=BLACK,     alignment=TA_LEFT),
        "table_cell_r":    _style("TCellR",  fontName="Helvetica",        fontSize=9,
                                   textColor=BLACK,     alignment=TA_RIGHT),
        "total_label":     _style("TotLbl",  fontName="Helvetica-Bold",   fontSize=10,
                                   textColor=DARK_BLUE, alignment=TA_RIGHT),
        "total_value":     _style("TotVal",  fontName="Helvetica-Bold",   fontSize=10,
                                   textColor=DARK_BLUE, alignment=TA_RIGHT),
        "grand_total_lbl": _style("GTLbl",   fontName="Helvetica-Bold",   fontSize=12,
                                   textColor=WHITE,     alignment=TA_RIGHT),
        "grand_total_val": _style("GTVal",   fontName="Helvetica-Bold",   fontSize=12,
                                   textColor=WHITE,     alignment=TA_RIGHT),
        "note":            _style("Note",    fontName="Helvetica-Oblique",fontSize=8.5,
                                   textColor=GRAY),
        "pagamento":       _style("Pag",     fontName="Helvetica-Bold",   fontSize=9,
                                   textColor=DARK_BLUE),
        "pagamento_val":   _style("PagVal",  fontName="Helvetica",        fontSize=9,
                                   textColor=BLACK),
        "footer":          _style("Footer",  fontName="Helvetica",        fontSize=7.5,
                                   textColor=GRAY,      alignment=TA_CENTER),
    }


def genera_pdf(data: Dict[str, Any], output_path: str, logo_path: str = "") -> str:
    """Genera il PDF della fattura e lo salva in output_path. Restituisce output_path."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2.5*cm,
    )

    s = _styles()
    w = A4[0] - 4*cm  # usable width
    story = []

    # ── HEADER: emittente (sx) + cliente (dx) ─────────────────────────────────
    em = data.get
    emittente_lines = [
        Paragraph(em("emittente_nome", ""), s["emittente_nome"]),
        Paragraph(em("emittente_titolo", ""), s["emittente_sub"]),
        Paragraph(em("emittente_indirizzo", ""), s["emittente_field"]),
        Paragraph(em("emittente_citta", ""), s["emittente_field"]),
    ]
    if em("emittente_cf"):
        emittente_lines.append(Paragraph(f"C.F. {em('emittente_cf')}", s["emittente_field"]))
    if em("emittente_piva"):
        emittente_lines.append(Paragraph(f"P.IVA {em('emittente_piva')}", s["emittente_field"]))
    if em("emittente_email"):
        emittente_lines.append(Paragraph(em("emittente_email"), s["emittente_field"]))
    if em("emittente_telefono"):
        emittente_lines.append(Paragraph(em("emittente_telefono"), s["emittente_field"]))

    cliente_lines = [
        Paragraph(em("cliente_nome", ""), s["cliente_nome"]),
    ]
    if em("cliente_cf"):
        cliente_lines.append(Paragraph(em("cliente_cf"), s["cliente_field"]))
    if em("cliente_piva"):
        cliente_lines.append(Paragraph(f"P.IVA {em('cliente_piva')}", s["cliente_field"]))
    if em("cliente_indirizzo"):
        for line in em("cliente_indirizzo").split("\n"):
            if line.strip():
                cliente_lines.append(Paragraph(line.strip(), s["cliente_field"]))

    # Logo o blocco testo emittente
    if logo_path and os.path.exists(logo_path):
        try:
            logo = Image(logo_path, width=4*cm, height=2*cm)
            logo.hAlign = "LEFT"
            em_block = [logo, Spacer(1, 3*mm)] + emittente_lines
        except Exception:
            em_block = emittente_lines
    else:
        em_block = emittente_lines

    header_table = Table(
        [[em_block, cliente_lines]],
        colWidths=[w * 0.55, w * 0.45],
    )
    header_table.setStyle(TableStyle([
        ("VALIGN",      (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",(0, 0), (-1, -1), 0),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 5*mm))
    story.append(HRFlowable(width="100%", thickness=1.5, color=DARK_BLUE))
    story.append(Spacer(1, 4*mm))

    # ── DATA + NUMERO FATTURA ─────────────────────────────────────────────────
    meta_data = [
        [Paragraph("Data:", s["fatt_label"]),
         Paragraph(em("data", ""), s["fatt_value"]),
         Paragraph("N. Fattura:", s["fatt_label"]),
         Paragraph(str(em("numero", "")), s["fatt_value"])],
    ]
    meta_table = Table(meta_data, colWidths=[2.2*cm, 4*cm, 2.5*cm, 3*cm])
    meta_table.setStyle(TableStyle([
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 5*mm))

    # ── TABELLA SERVIZI ───────────────────────────────────────────────────────
    righe: List[Dict] = data.get("righe", [])

    has_qty = any(float(r.get("quantita", 1)) != 1 for r in righe)
    has_price = any(float(r.get("prezzo_unitario", 0)) != float(r.get("totale", 0)) for r in righe)
    detailed = has_qty or has_price

    if detailed:
        col_w = [w * 0.50, w * 0.12, w * 0.18, w * 0.20]
        th = [
            Paragraph("Descrizione", s["table_header"]),
            Paragraph("Qta", s["table_header"]),
            Paragraph("Prezzo unit.", s["table_header"]),
            Paragraph("Importo", s["table_header"]),
        ]
        table_data = [th]
        for r in righe:
            qty = float(r.get("quantita", 1))
            price = float(r.get("prezzo_unitario", 0))
            tot = float(r.get("totale", 0))
            table_data.append([
                Paragraph(r.get("descrizione", ""), s["table_cell"]),
                Paragraph(f"{qty:g}", s["table_cell_r"]),
                Paragraph(f"€ {price:,.2f}", s["table_cell_r"]),
                Paragraph(f"€ {tot:,.2f}", s["table_cell_r"]),
            ])
    else:
        col_w = [w * 0.75, w * 0.25]
        th = [
            Paragraph("Descrizione", s["table_header"]),
            Paragraph("Importo", s["table_header"]),
        ]
        table_data = [th]
        for r in righe:
            tot = float(r.get("totale", 0))
            table_data.append([
                Paragraph(r.get("descrizione", ""), s["table_cell"]),
                Paragraph(f"€ {tot:,.2f}", s["table_cell_r"]),
            ])

    svc_table = Table(table_data, colWidths=col_w, repeatRows=1)
    svc_table.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0), DARK_BLUE),
        ("TEXTCOLOR",    (0, 0), (-1, 0), WHITE),
        ("ROWBACKGROUNDS",(0, 1),(-1, -1), [WHITE, LIGHT_GRAY]),
        ("GRID",         (0, 0), (-1, -1), 0.25, colors.HexColor("#d0d0d0")),
        ("LINEABOVE",    (0, 0), (-1, 0), 0, WHITE),
        ("ALIGN",        (-1, 0), (-1, -1), "RIGHT"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING",   (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
    ]))
    story.append(svc_table)
    story.append(Spacer(1, 5*mm))

    # ── RIEPILOGO IMPORTI ─────────────────────────────────────────────────────
    subtotale       = float(data.get("subtotale", 0))
    iva_perc        = float(data.get("iva_percentuale", 0))
    iva_importo     = float(data.get("iva_importo", 0))
    enpap_perc      = float(data.get("enpap_percentuale", 0))
    enpap_importo   = float(data.get("enpap_importo", 0))
    bollo           = float(data.get("bollo", 0))
    totale          = float(data.get("totale", 0))

    summary_rows = []
    if len(righe) > 1 or iva_importo or enpap_importo or bollo:
        summary_rows.append(
            [Paragraph("Parziale", s["total_label"]),
             Paragraph(f"€ {subtotale:,.2f}", s["total_value"])]
        )

    if iva_importo:
        label = f"IVA {iva_perc:g}%"
        summary_rows.append(
            [Paragraph(label, s["total_label"]),
             Paragraph(f"€ {iva_importo:,.2f}", s["total_value"])]
        )

    if enpap_importo:
        label = f"Contributo Cassa Previdenza ENPAP {enpap_perc:g}%"
        summary_rows.append(
            [Paragraph(label, s["total_label"]),
             Paragraph(f"€ {enpap_importo:,.2f}", s["total_value"])]
        )

    if bollo:
        summary_rows.append(
            [Paragraph("Marca da bollo", s["total_label"]),
             Paragraph(f"€ {bollo:,.2f}", s["total_value"])]
        )

    if summary_rows:
        sum_table = Table(summary_rows, colWidths=[w * 0.75, w * 0.25])
        sum_table.setStyle(TableStyle([
            ("ALIGN",        (0, 0), (0, -1), "RIGHT"),
            ("ALIGN",        (1, 0), (1, -1), "RIGHT"),
            ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING",  (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING",   (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 3),
            ("LINEBELOW",    (0, -1), (-1, -1), 0.5, GRAY),
        ]))
        story.append(sum_table)
        story.append(Spacer(1, 2*mm))

    # Totale finale
    total_data = [
        [Paragraph("TOTALE FATTURA", s["grand_total_lbl"]),
         Paragraph(f"€ {totale:,.2f}", s["grand_total_val"])]
    ]
    total_table = Table(total_data, colWidths=[w * 0.75, w * 0.25])
    total_table.setStyle(TableStyle([
        ("BACKGROUND",   (0, 0), (-1, -1), DARK_BLUE),
        ("ALIGN",        (0, 0), (0, -1), "RIGHT"),
        ("ALIGN",        (1, 0), (1, -1), "RIGHT"),
        ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",  (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING",   (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
        ("ROUNDEDCORNERS", [4]),
    ]))
    story.append(total_table)
    story.append(Spacer(1, 6*mm))

    # ── PAGAMENTO ─────────────────────────────────────────────────────────────
    metodo = data.get("metodo_pagamento", "")
    iban   = data.get("emittente_iban", "")
    note   = data.get("note", "")

    pay_rows = []
    if metodo:
        pay_rows.append([
            Paragraph("Metodologia di pagamento:", s["pagamento"]),
            Paragraph(metodo, s["pagamento_val"]),
        ])
    if iban:
        pay_rows.append([
            Paragraph("IBAN:", s["pagamento"]),
            Paragraph(iban, s["pagamento_val"]),
        ])

    if pay_rows:
        pay_table = Table(pay_rows, colWidths=[5.5*cm, w - 5.5*cm])
        pay_table.setStyle(TableStyle([
            ("VALIGN",       (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING",  (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING",   (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING",(0, 0), (-1, -1), 2),
        ]))
        story.append(pay_table)

    if note:
        story.append(Spacer(1, 3*mm))
        story.append(Paragraph(f"Note: {note}", s["note"]))

    # ── FOOTER ────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 8*mm))
    story.append(HRFlowable(width="100%", thickness=0.5, color=GRAY))
    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(
        "Tutti i dati sopra riportati sono obbligatori ai sensi di legge.",
        s["footer"]
    ))

    doc.build(story)
    return output_path


def get_pdf_path(pdf_dir: str, anno: int, numero: int) -> str:
    mese = datetime.now().strftime("%m")
    folder = os.path.join(pdf_dir, str(anno), mese)
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, f"fattura_{anno}_{numero:04d}.pdf")
