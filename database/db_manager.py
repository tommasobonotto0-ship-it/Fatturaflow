"""SQLite database layer per FatturaFlow."""

import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional


class DatabaseManager:
    def __init__(self, db_path: str):
        self.db_path = db_path

    # ------------------------------------------------------------------ #
    #  Connection                                                          #
    # ------------------------------------------------------------------ #
    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # ------------------------------------------------------------------ #
    #  Schema                                                              #
    # ------------------------------------------------------------------ #
    def initialize(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS impostazioni (
                    chiave TEXT PRIMARY KEY,
                    valore TEXT
                );

                CREATE TABLE IF NOT EXISTS clienti (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    codice_fiscale TEXT DEFAULT '',
                    partita_iva TEXT DEFAULT '',
                    indirizzo TEXT DEFAULT '',
                    citta TEXT DEFAULT '',
                    cap TEXT DEFAULT '',
                    provincia TEXT DEFAULT '',
                    email TEXT DEFAULT '',
                    telefono TEXT DEFAULT '',
                    note TEXT DEFAULT '',
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS fatture (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    numero INTEGER NOT NULL,
                    anno INTEGER NOT NULL,
                    data TEXT NOT NULL,
                    cliente_nome TEXT DEFAULT '',
                    cliente_cf TEXT DEFAULT '',
                    cliente_piva TEXT DEFAULT '',
                    cliente_indirizzo TEXT DEFAULT '',
                    emittente_nome TEXT DEFAULT '',
                    emittente_titolo TEXT DEFAULT '',
                    emittente_indirizzo TEXT DEFAULT '',
                    emittente_citta TEXT DEFAULT '',
                    emittente_cf TEXT DEFAULT '',
                    emittente_piva TEXT DEFAULT '',
                    emittente_iban TEXT DEFAULT '',
                    emittente_email TEXT DEFAULT '',
                    emittente_telefono TEXT DEFAULT '',
                    subtotale REAL DEFAULT 0,
                    iva_percentuale REAL DEFAULT 0,
                    iva_importo REAL DEFAULT 0,
                    enpap_percentuale REAL DEFAULT 0,
                    enpap_importo REAL DEFAULT 0,
                    bollo REAL DEFAULT 0,
                    totale REAL DEFAULT 0,
                    metodo_pagamento TEXT DEFAULT 'Bonifico bancario',
                    stato_pagamento TEXT DEFAULT 'In attesa',
                    note TEXT DEFAULT '',
                    pdf_path TEXT DEFAULT '',
                    created_at TEXT DEFAULT (datetime('now')),
                    updated_at TEXT DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS righe_fattura (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fattura_id INTEGER NOT NULL,
                    descrizione TEXT DEFAULT '',
                    quantita REAL DEFAULT 1,
                    prezzo_unitario REAL DEFAULT 0,
                    totale REAL DEFAULT 0,
                    FOREIGN KEY (fattura_id) REFERENCES fatture(id) ON DELETE CASCADE
                );
            """)

            defaults = [
                ("emittente_nome",      "DOTT.SSA BORRONI FEDERICA"),
                ("emittente_titolo",    "Psicologa - Psicoterapeuta"),
                ("emittente_indirizzo", "Viale E. Bezzi 75"),
                ("emittente_citta",     "20146 Milano"),
                ("emittente_cf",        "BRRFRC69A60F205R"),
                ("emittente_piva",      "11821790968"),
                ("emittente_iban",      ""),
                ("emittente_email",     "studiofederica.borroni@gmail.com"),
                ("emittente_telefono",  ""),
                ("openai_api_key",      ""),
                ("enpap_percentuale",   "2"),
                ("bollo_importo",       "2.00"),
                ("iva_percentuale",     "0"),
                ("metodo_pagamento_default", "Bonifico bancario"),
                ("logo_path",           ""),
            ]
            for k, v in defaults:
                conn.execute(
                    "INSERT OR IGNORE INTO impostazioni (chiave, valore) VALUES (?, ?)",
                    (k, v)
                )

    # ------------------------------------------------------------------ #
    #  Settings                                                            #
    # ------------------------------------------------------------------ #
    def get_setting(self, key: str, default: str = "") -> str:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT valore FROM impostazioni WHERE chiave = ?", (key,)
            ).fetchone()
            return row["valore"] if row else default

    def save_setting(self, key: str, value: str):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO impostazioni (chiave, valore) VALUES (?, ?)",
                (key, value)
            )

    def get_all_settings(self) -> Dict[str, str]:
        with self._conn() as conn:
            rows = conn.execute("SELECT chiave, valore FROM impostazioni").fetchall()
            return {r["chiave"]: r["valore"] for r in rows}

    def save_all_settings(self, settings: Dict[str, str]):
        with self._conn() as conn:
            for k, v in settings.items():
                conn.execute(
                    "INSERT OR REPLACE INTO impostazioni (chiave, valore) VALUES (?, ?)",
                    (k, v)
                )

    # ------------------------------------------------------------------ #
    #  Fatture                                                             #
    # ------------------------------------------------------------------ #
    def get_next_numero(self, anno: Optional[int] = None) -> int:
        anno = anno or datetime.now().year
        with self._conn() as conn:
            row = conn.execute(
                "SELECT COALESCE(MAX(numero), 0) + 1 AS n FROM fatture WHERE anno = ?",
                (anno,)
            ).fetchone()
            return row["n"]

    def save_fattura(self, data: Dict[str, Any]) -> int:
        fid = data.get("id")
        righe = data.get("righe", [])

        cols_vals = {
            "numero":              data.get("numero", 1),
            "anno":                data.get("anno", datetime.now().year),
            "data":                data.get("data", ""),
            "cliente_nome":        data.get("cliente_nome", ""),
            "cliente_cf":          data.get("cliente_cf", ""),
            "cliente_piva":        data.get("cliente_piva", ""),
            "cliente_indirizzo":   data.get("cliente_indirizzo", ""),
            "emittente_nome":      data.get("emittente_nome", ""),
            "emittente_titolo":    data.get("emittente_titolo", ""),
            "emittente_indirizzo": data.get("emittente_indirizzo", ""),
            "emittente_citta":     data.get("emittente_citta", ""),
            "emittente_cf":        data.get("emittente_cf", ""),
            "emittente_piva":      data.get("emittente_piva", ""),
            "emittente_iban":      data.get("emittente_iban", ""),
            "emittente_email":     data.get("emittente_email", ""),
            "emittente_telefono":  data.get("emittente_telefono", ""),
            "subtotale":           data.get("subtotale", 0),
            "iva_percentuale":     data.get("iva_percentuale", 0),
            "iva_importo":         data.get("iva_importo", 0),
            "enpap_percentuale":   data.get("enpap_percentuale", 0),
            "enpap_importo":       data.get("enpap_importo", 0),
            "bollo":               data.get("bollo", 0),
            "totale":              data.get("totale", 0),
            "metodo_pagamento":    data.get("metodo_pagamento", "Bonifico bancario"),
            "stato_pagamento":     data.get("stato_pagamento", "In attesa"),
            "note":                data.get("note", ""),
            "pdf_path":            data.get("pdf_path", ""),
        }

        with self._conn() as conn:
            if fid:
                set_clause = ", ".join(f"{k}=?" for k in cols_vals)
                conn.execute(
                    f"UPDATE fatture SET {set_clause}, updated_at=datetime('now') WHERE id=?",
                    list(cols_vals.values()) + [fid]
                )
                conn.execute("DELETE FROM righe_fattura WHERE fattura_id=?", (fid,))
            else:
                keys = ", ".join(cols_vals.keys())
                placeholders = ", ".join(["?"] * len(cols_vals))
                cur = conn.execute(
                    f"INSERT INTO fatture ({keys}) VALUES ({placeholders})",
                    list(cols_vals.values())
                )
                fid = cur.lastrowid

            for r in righe:
                conn.execute(
                    "INSERT INTO righe_fattura (fattura_id, descrizione, quantita, prezzo_unitario, totale)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (fid, r.get("descrizione", ""), r.get("quantita", 1),
                     r.get("prezzo_unitario", 0), r.get("totale", 0))
                )
        return fid

    def get_fattura(self, fid: int) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM fatture WHERE id=?", (fid,)).fetchone()
            if not row:
                return None
            result = dict(row)
            rows = conn.execute(
                "SELECT * FROM righe_fattura WHERE fattura_id=? ORDER BY id", (fid,)
            ).fetchall()
            result["righe"] = [dict(r) for r in rows]
            return result

    def list_fatture(self, filters: Optional[Dict] = None) -> List[Dict]:
        query = "SELECT * FROM fatture WHERE 1=1"
        params: List[Any] = []

        if filters:
            if filters.get("search"):
                query += " AND (cliente_nome LIKE ? OR CAST(numero AS TEXT) LIKE ?)"
                s = f"%{filters['search']}%"
                params += [s, s]
            if filters.get("anno"):
                query += " AND anno=?"
                params.append(filters["anno"])
            if filters.get("stato_pagamento"):
                query += " AND stato_pagamento=?"
                params.append(filters["stato_pagamento"])
            if filters.get("metodo_pagamento"):
                query += " AND metodo_pagamento=?"
                params.append(filters["metodo_pagamento"])

        query += " ORDER BY anno DESC, numero DESC"

        with self._conn() as conn:
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    def delete_fattura(self, fid: int):
        with self._conn() as conn:
            conn.execute("DELETE FROM righe_fattura WHERE fattura_id=?", (fid,))
            conn.execute("DELETE FROM fatture WHERE id=?", (fid,))

    def update_pdf_path(self, fid: int, path: str):
        with self._conn() as conn:
            conn.execute("UPDATE fatture SET pdf_path=? WHERE id=?", (path, fid))

    def update_stato(self, fid: int, stato: str):
        with self._conn() as conn:
            conn.execute("UPDATE fatture SET stato_pagamento=? WHERE id=?", (stato, fid))

    # ------------------------------------------------------------------ #
    #  Clienti                                                             #
    # ------------------------------------------------------------------ #
    def list_clienti(self, search: str = "") -> List[Dict]:
        with self._conn() as conn:
            if search:
                rows = conn.execute(
                    "SELECT * FROM clienti WHERE nome LIKE ? ORDER BY nome",
                    (f"%{search}%",)
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM clienti ORDER BY nome").fetchall()
            return [dict(r) for r in rows]

    def save_cliente(self, data: Dict) -> int:
        cid = data.get("id")
        fields = {
            "nome":            data.get("nome", ""),
            "codice_fiscale":  data.get("codice_fiscale", ""),
            "partita_iva":     data.get("partita_iva", ""),
            "indirizzo":       data.get("indirizzo", ""),
            "citta":           data.get("citta", ""),
            "cap":             data.get("cap", ""),
            "provincia":       data.get("provincia", ""),
            "email":           data.get("email", ""),
            "telefono":        data.get("telefono", ""),
            "note":            data.get("note", ""),
        }
        with self._conn() as conn:
            if cid:
                set_clause = ", ".join(f"{k}=?" for k in fields)
                conn.execute(
                    f"UPDATE clienti SET {set_clause}, updated_at=datetime('now') WHERE id=?",
                    list(fields.values()) + [cid]
                )
            else:
                keys = ", ".join(fields.keys())
                ph = ", ".join(["?"] * len(fields))
                cur = conn.execute(
                    f"INSERT INTO clienti ({keys}) VALUES ({ph})",
                    list(fields.values())
                )
                cid = cur.lastrowid
        return cid

    # ------------------------------------------------------------------ #
    #  Statistics                                                          #
    # ------------------------------------------------------------------ #
    def get_statistics(self, anno: Optional[int] = None) -> Dict[str, Any]:
        anno = anno or datetime.now().year
        stats: Dict[str, Any] = {}

        with self._conn() as conn:
            # Annual revenue
            r = conn.execute(
                "SELECT COALESCE(SUM(totale),0) AS t FROM fatture WHERE anno=?", (anno,)
            ).fetchone()
            stats["fatturato_anno"] = r["t"]

            # Monthly breakdown (data format: DD/MM/YYYY)
            rows = conn.execute("""
                SELECT
                    CAST(SUBSTR(data,4,2) AS INTEGER) AS mese,
                    COALESCE(SUM(totale),0) AS total,
                    COUNT(*) AS cnt
                FROM fatture WHERE anno=?
                GROUP BY mese ORDER BY mese
            """, (anno,)).fetchall()
            stats["mensile"] = {
                r["mese"]: {"total": r["total"], "count": r["cnt"]} for r in rows
            }

            # Top clients
            rows = conn.execute("""
                SELECT cliente_nome, COALESCE(SUM(totale),0) AS total, COUNT(*) AS cnt
                FROM fatture WHERE anno=?
                GROUP BY cliente_nome ORDER BY total DESC LIMIT 5
            """, (anno,)).fetchall()
            stats["top_clienti"] = [dict(r) for r in rows]

            # Counts
            r = conn.execute(
                "SELECT COUNT(*) AS c FROM fatture WHERE anno=?", (anno,)
            ).fetchone()
            stats["num_fatture"] = r["c"]

            r = conn.execute(
                "SELECT AVG(totale) AS a FROM fatture WHERE anno=?", (anno,)
            ).fetchone()
            stats["media_fattura"] = r["a"] or 0

            r = conn.execute(
                "SELECT COUNT(*) AS c, COALESCE(SUM(totale),0) AS t"
                " FROM fatture WHERE stato_pagamento!='Pagata' AND anno=?", (anno,)
            ).fetchone()
            stats["non_pagate_count"] = r["c"]
            stats["non_pagate_total"] = r["t"]

            r = conn.execute(
                "SELECT COALESCE(SUM(iva_importo),0) AS t FROM fatture WHERE anno=?", (anno,)
            ).fetchone()
            stats["iva_totale"] = r["t"]

        return stats

    def get_anni(self) -> List[int]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT DISTINCT anno FROM fatture ORDER BY anno DESC"
            ).fetchall()
            return [r["anno"] for r in rows] or [datetime.now().year]
