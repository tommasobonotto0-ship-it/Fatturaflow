"""Data models per FatturaFlow."""

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class RigaFattura:
    descrizione: str = ""
    quantita: float = 1.0
    prezzo_unitario: float = 0.0
    totale: float = 0.0
    id: Optional[int] = None
    fattura_id: Optional[int] = None

    def calcola_totale(self):
        self.totale = round(self.quantita * self.prezzo_unitario, 2)
        return self.totale

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fattura_id": self.fattura_id,
            "descrizione": self.descrizione,
            "quantita": self.quantita,
            "prezzo_unitario": self.prezzo_unitario,
            "totale": self.totale,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "RigaFattura":
        return cls(
            id=d.get("id"),
            fattura_id=d.get("fattura_id"),
            descrizione=d.get("descrizione", ""),
            quantita=float(d.get("quantita", 1)),
            prezzo_unitario=float(d.get("prezzo_unitario", 0)),
            totale=float(d.get("totale", 0)),
        )


@dataclass
class Fattura:
    numero: int = 1
    anno: int = 2024
    data: str = ""

    # Emittente
    emittente_nome: str = ""
    emittente_titolo: str = ""
    emittente_indirizzo: str = ""
    emittente_citta: str = ""
    emittente_cf: str = ""
    emittente_piva: str = ""
    emittente_iban: str = ""
    emittente_email: str = ""
    emittente_telefono: str = ""

    # Cliente
    cliente_nome: str = ""
    cliente_cf: str = ""
    cliente_piva: str = ""
    cliente_indirizzo: str = ""

    # Righe
    righe: List[RigaFattura] = field(default_factory=list)

    # Totali
    subtotale: float = 0.0
    iva_percentuale: float = 0.0
    iva_importo: float = 0.0
    enpap_percentuale: float = 0.0
    enpap_importo: float = 0.0
    bollo: float = 0.0
    totale: float = 0.0

    # Pagamento
    metodo_pagamento: str = "Bonifico bancario"
    stato_pagamento: str = "In attesa"
    note: str = ""
    pdf_path: str = ""
    id: Optional[int] = None

    def calcola_totali(self):
        self.subtotale = round(sum(r.totale for r in self.righe), 2)
        self.iva_importo = round(self.subtotale * self.iva_percentuale / 100, 2)
        self.enpap_importo = round(self.subtotale * self.enpap_percentuale / 100, 2)
        self.totale = round(
            self.subtotale + self.iva_importo + self.enpap_importo + self.bollo, 2
        )
        return self.totale

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "numero": self.numero,
            "anno": self.anno,
            "data": self.data,
            "emittente_nome": self.emittente_nome,
            "emittente_titolo": self.emittente_titolo,
            "emittente_indirizzo": self.emittente_indirizzo,
            "emittente_citta": self.emittente_citta,
            "emittente_cf": self.emittente_cf,
            "emittente_piva": self.emittente_piva,
            "emittente_iban": self.emittente_iban,
            "emittente_email": self.emittente_email,
            "emittente_telefono": self.emittente_telefono,
            "cliente_nome": self.cliente_nome,
            "cliente_cf": self.cliente_cf,
            "cliente_piva": self.cliente_piva,
            "cliente_indirizzo": self.cliente_indirizzo,
            "subtotale": self.subtotale,
            "iva_percentuale": self.iva_percentuale,
            "iva_importo": self.iva_importo,
            "enpap_percentuale": self.enpap_percentuale,
            "enpap_importo": self.enpap_importo,
            "bollo": self.bollo,
            "totale": self.totale,
            "metodo_pagamento": self.metodo_pagamento,
            "stato_pagamento": self.stato_pagamento,
            "note": self.note,
            "pdf_path": self.pdf_path,
            "righe": [r.to_dict() for r in self.righe],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Fattura":
        f = cls(
            id=d.get("id"),
            numero=d.get("numero", 1),
            anno=d.get("anno", 2024),
            data=d.get("data", ""),
            emittente_nome=d.get("emittente_nome", ""),
            emittente_titolo=d.get("emittente_titolo", ""),
            emittente_indirizzo=d.get("emittente_indirizzo", ""),
            emittente_citta=d.get("emittente_citta", ""),
            emittente_cf=d.get("emittente_cf", ""),
            emittente_piva=d.get("emittente_piva", ""),
            emittente_iban=d.get("emittente_iban", ""),
            emittente_email=d.get("emittente_email", ""),
            emittente_telefono=d.get("emittente_telefono", ""),
            cliente_nome=d.get("cliente_nome", ""),
            cliente_cf=d.get("cliente_cf", ""),
            cliente_piva=d.get("cliente_piva", ""),
            cliente_indirizzo=d.get("cliente_indirizzo", ""),
            subtotale=float(d.get("subtotale", 0)),
            iva_percentuale=float(d.get("iva_percentuale", 0)),
            iva_importo=float(d.get("iva_importo", 0)),
            enpap_percentuale=float(d.get("enpap_percentuale", 0)),
            enpap_importo=float(d.get("enpap_importo", 0)),
            bollo=float(d.get("bollo", 0)),
            totale=float(d.get("totale", 0)),
            metodo_pagamento=d.get("metodo_pagamento", "Bonifico bancario"),
            stato_pagamento=d.get("stato_pagamento", "In attesa"),
            note=d.get("note", ""),
            pdf_path=d.get("pdf_path", ""),
        )
        f.righe = [RigaFattura.from_dict(r) for r in d.get("righe", [])]
        return f
