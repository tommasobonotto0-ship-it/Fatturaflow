"""Integrazione OpenAI per FatturaFlow."""

from __future__ import annotations
import re
from typing import Optional


def _get_client(api_key: str):
    from openai import OpenAI
    return OpenAI(api_key=api_key)


def _chat(api_key: str, system: str, user: str, max_tokens: int = 400) -> str:
    client = _get_client(api_key)
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        max_tokens=max_tokens,
        temperature=0.7,
    )
    return resp.choices[0].message.content.strip()


# ── Funzioni esposte all'UI ────────────────────────────────────────────────────

def genera_descrizione(keywords: str, api_key: str) -> str:
    """Genera una descrizione professionale da parole chiave."""
    system = (
        "Sei un assistente esperto in fatturazione italiana. "
        "Trasforma le parole chiave fornite in una descrizione professionale, "
        "chiara e formale adatta a una fattura professionale italiana. "
        "Rispondi con SOLO la descrizione, senza spiegazioni."
    )
    user = f"Parole chiave: {keywords}"
    return _chat(api_key, system, user, max_tokens=150)


def correggi_testo(testo: str, api_key: str) -> str:
    """Corregge ortografia e grammatica di un testo."""
    system = (
        "Sei un correttore di testi professionali italiani. "
        "Correggi ortografia, grammatica e punteggiatura del testo fornito "
        "mantenendone il significato. Rispondi con SOLO il testo corretto."
    )
    user = testo
    return _chat(api_key, system, user, max_tokens=300)


def suggerisci_descrizione(cliente: str, storico: list[str], api_key: str) -> str:
    """Suggerisce una descrizione basandosi sullo storico del cliente."""
    storico_str = "\n".join(f"- {d}" for d in storico[:5]) if storico else "Nessuno storico disponibile."
    system = (
        "Sei un assistente esperto in fatturazione italiana. "
        "Suggerisci una descrizione per una nuova fattura basandoti "
        "sullo storico del cliente."
    )
    user = (
        f"Cliente: {cliente}\n"
        f"Storico descrizioni:\n{storico_str}\n\n"
        "Suggerisci una nuova descrizione professionale per la prossima fattura."
    )
    return _chat(api_key, system, user, max_tokens=150)


def riassunto_statistiche(stats: dict, api_key: str) -> str:
    """Genera un riassunto intelligente delle statistiche."""
    system = (
        "Sei un consulente finanziario specializzato in liberi professionisti italiani. "
        "Analizza le statistiche fornite e dai un commento utile e pratico in italiano, "
        "massimo 4 frasi."
    )
    user = (
        f"Fatturato annuo: € {stats.get('fatturato_anno', 0):,.2f}\n"
        f"Numero fatture: {stats.get('num_fatture', 0)}\n"
        f"Media fattura: € {stats.get('media_fattura', 0):,.2f}\n"
        f"Fatture non pagate: {stats.get('non_pagate_count', 0)} "
        f"(€ {stats.get('non_pagate_total', 0):,.2f})\n"
        f"IVA totale: € {stats.get('iva_totale', 0):,.2f}"
    )
    return _chat(api_key, system, user, max_tokens=250)


def consiglio_fiscale(contesto: str, api_key: str) -> str:
    """Fornisce suggerimenti fiscali semplici per professionisti italiani."""
    system = (
        "Sei un consulente fiscale specializzato in liberi professionisti italiani. "
        "Fornisci consigli pratici e semplici in italiano. "
        "IMPORTANTE: specifica sempre che per decisioni importanti è necessario "
        "consultare un commercialista. Massimo 5 frasi."
    )
    user = contesto
    return _chat(api_key, system, user, max_tokens=300)


def compila_fattura_smart(descrizione_libera: str, api_key: str) -> dict:
    """
    Da una descrizione in linguaggio naturale estrae i campi per la fattura.
    Esempio: "fattura a Mario Rossi per 3 sedute da 80€ ciascuna in maggio"
    """
    system = (
        "Sei un assistente per la fatturazione italiana. "
        "Dall'input dell'utente estrai i seguenti dati in formato JSON:\n"
        "{\n"
        '  "cliente_nome": "...",\n'
        '  "descrizione": "...",\n'
        '  "quantita": numero,\n'
        '  "prezzo_unitario": numero,\n'
        '  "note": "..."\n'
        "}\n"
        "Se un campo non è deducibile, usa stringa vuota o 0. "
        "Rispondi SOLO con il JSON, nessuna spiegazione."
    )
    result = _chat(api_key, system, descrizione_libera, max_tokens=200)
    try:
        import json
        # Estrae il JSON anche se ci sono backtick o altro testo attorno
        match = re.search(r'\{.*\}', result, re.DOTALL)
        if match:
            return json.loads(match.group())
    except Exception:
        pass
    return {}


def chat_libera(messaggio: str, api_key: str) -> str:
    """Chat libera con contesto fatturazione."""
    system = (
        "Sei FatturaFlow AI, un assistente intelligente integrato in un'app "
        "di fatturazione professionale italiana. Aiuti i professionisti con "
        "domande su fatturazione, ENPAP, marca da bollo, regime forfettario, "
        "e gestione clienti. Rispondi in italiano, in modo chiaro e conciso."
    )
    return _chat(api_key, system, messaggio, max_tokens=400)
