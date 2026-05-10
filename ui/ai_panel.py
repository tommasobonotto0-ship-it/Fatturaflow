"""Pannello AI Assistant — integrazione OpenAI."""

from __future__ import annotations
import threading
from typing import Callable, Optional

import customtkinter as ctk


MODES = {
    "💬  Chat libera":                 "chat",
    "✍️  Genera descrizione":           "descrizione",
    "🔧  Correggi testo":              "correzione",
    "📊  Riassunto statistiche":        "statistiche",
    "🏛  Consiglio fiscale":            "fiscale",
    "⚡  Compila fattura smart":        "compila",
}


class AIPanel(ctk.CTkFrame):
    def __init__(self, parent, db, on_apply: Optional[Callable] = None):
        super().__init__(parent, corner_radius=0,
                          fg_color=("gray93", "gray13"))
        self.db = db
        self.on_apply = on_apply
        self._build()

    def _build(self):
        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # ── Header ────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))

        ctk.CTkLabel(hdr, text="🤖  AI Assistant",
                      font=ctk.CTkFont(size=16, weight="bold"),
                      text_color=("#1a3a5c", "#7ab3d6")).pack(side="left")

        # API key status
        self.api_status = ctk.CTkLabel(hdr, text="",
                                        font=ctk.CTkFont(size=11))
        self.api_status.pack(side="right")
        self._check_api_key()

        # ── Selettore modalità ────────────────────────────────────────
        mode_frame = ctk.CTkFrame(self, fg_color="transparent")
        mode_frame.grid(row=1, column=0, sticky="ew", padx=16, pady=4)

        ctk.CTkLabel(mode_frame, text="Modalità:",
                      font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 8))
        self.mode_menu = ctk.CTkOptionMenu(
            mode_frame, width=230,
            values=list(MODES.keys()),
            command=self._on_mode_change
        )
        self.mode_menu.set(list(MODES.keys())[0])
        self.mode_menu.pack(side="left")

        # ── Hint contestuale ──────────────────────────────────────────
        self.hint_lbl = ctk.CTkLabel(
            self, text="Scrivi un messaggio e premi Invia.",
            font=ctk.CTkFont(size=11, slant="italic"),
            text_color=("gray50", "gray60"), wraplength=420, justify="left"
        )
        self.hint_lbl.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 4))

        # ── Area chat ─────────────────────────────────────────────────
        self.chat_box = ctk.CTkTextbox(
            self, corner_radius=10, state="disabled",
            font=ctk.CTkFont(size=12), wrap="word"
        )
        self.chat_box.grid(row=3, column=0, sticky="nsew", padx=16, pady=4)
        # Tag colori
        self.chat_box._textbox.tag_config("user",   foreground="#2d6a9f", font=("Helvetica", 12, "bold"))
        self.chat_box._textbox.tag_config("ai",     foreground="#27ae60")
        self.chat_box._textbox.tag_config("system", foreground="gray")
        self.chat_box._textbox.tag_config("error",  foreground="#e74c3c")

        # ── Input area ────────────────────────────────────────────────
        input_frame = ctk.CTkFrame(self, fg_color=("gray88", "gray22"),
                                    corner_radius=12)
        input_frame.grid(row=4, column=0, sticky="ew", padx=16, pady=(4, 12))
        input_frame.grid_columnconfigure(0, weight=1)

        self.input_box = ctk.CTkTextbox(
            input_frame, height=72, corner_radius=8,
            font=ctk.CTkFont(size=13), wrap="word"
        )
        self.input_box.grid(row=0, column=0, sticky="ew",
                             padx=(10, 4), pady=10)
        self.input_box.bind("<Return>", self._on_enter)
        self.input_box.bind("<Shift-Return>", lambda e: None)

        btn_col = ctk.CTkFrame(input_frame, fg_color="transparent")
        btn_col.grid(row=0, column=1, padx=(0, 10), pady=10)

        self.send_btn = ctk.CTkButton(
            btn_col, text="Invia ↑", width=90, height=34,
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._send
        )
        self.send_btn.pack(pady=(0, 6))

        self.apply_btn = ctk.CTkButton(
            btn_col, text="Applica →", width=90, height=34,
            fg_color=("#27ae60", "#1e8449"),
            font=ctk.CTkFont(size=12),
            command=self._apply_last,
            state="disabled"
        )
        self.apply_btn.pack()

        self._last_ai_data: Optional[dict] = None
        self._last_mode: str = "chat"

        self._add_system_msg(
            "Benvenuto in FatturaFlow AI! Seleziona una modalità e scrivi il tuo messaggio.\n"
            "Configura la tua API key OpenAI nelle Impostazioni per iniziare."
        )

    # ── API key ───────────────────────────────────────────────────────
    def _check_api_key(self):
        key = self.db.get_setting("openai_api_key", "")
        if key:
            self.api_status.configure(text="✅ API Key configurata",
                                       text_color=("#27ae60", "#1e8449"))
        else:
            self.api_status.configure(text="⚠️ API Key mancante",
                                       text_color=("#e74c3c", "#e74c3c"))

    def _on_mode_change(self, mode: str):
        hints = {
            "💬  Chat libera":            "Fai qualsiasi domanda sulla fatturazione...",
            "✍️  Genera descrizione":      "Es: sedute di psicoterapia maggio giugno",
            "🔧  Correggi testo":          "Incolla il testo da correggere...",
            "📊  Riassunto statistiche":   "Premi Invia per analizzare le statistiche correnti.",
            "🏛  Consiglio fiscale":       "Es: Come funziona la marca da bollo?",
            "⚡  Compila fattura smart":   "Es: fattura a Mario Rossi 3 sedute 80€ maggio",
        }
        self.hint_lbl.configure(text=hints.get(mode, ""))

    # ── Invio ─────────────────────────────────────────────────────────
    def _on_enter(self, event):
        if event.state & 0x1:  # Shift+Enter: a capo
            return
        self._send()
        return "break"

    def _send(self):
        api_key = self.db.get_setting("openai_api_key", "")
        if not api_key:
            self._add_error("⚠️ API Key non configurata. Vai in Impostazioni → OpenAI API Key.")
            return

        mode_label = self.mode_menu.get()
        mode = MODES.get(mode_label, "chat")
        text = self.input_box.get("1.0", "end").strip()

        # Modalità statistiche non richiede input testo
        if mode != "statistiche" and not text:
            return

        self.input_box.delete("1.0", "end")
        self._add_user_msg(text or "[richiesta statistiche]")
        self.send_btn.configure(state="disabled", text="…")
        self._last_mode = mode
        self._last_ai_data = None
        self.apply_btn.configure(state="disabled")

        threading.Thread(
            target=self._call_ai,
            args=(mode, text, api_key),
            daemon=True
        ).start()

    def _call_ai(self, mode: str, text: str, api_key: str):
        try:
            from ai import ai_assistant as ai

            if mode == "chat":
                result = ai.chat_libera(text, api_key)
                self.after(0, self._add_ai_msg, result)

            elif mode == "descrizione":
                result = ai.genera_descrizione(text, api_key)
                self.after(0, self._add_ai_msg, result)
                self.after(0, lambda: self.apply_btn.configure(state="normal"))
                self._last_ai_data = {"descrizione": result}

            elif mode == "correzione":
                result = ai.correggi_testo(text, api_key)
                self.after(0, self._add_ai_msg, result)
                self.after(0, lambda: self.apply_btn.configure(state="normal"))
                self._last_ai_data = {"descrizione": result}

            elif mode == "statistiche":
                stats = self.db.get_statistics()
                result = ai.riassunto_statistiche(stats, api_key)
                self.after(0, self._add_ai_msg, result)

            elif mode == "fiscale":
                result = ai.consiglio_fiscale(text, api_key)
                self.after(0, self._add_ai_msg, result)

            elif mode == "compila":
                data = ai.compila_fattura_smart(text, api_key)
                if data:
                    summary = "\n".join(f"  • {k}: {v}" for k, v in data.items() if v)
                    self.after(0, self._add_ai_msg,
                                f"Ho estratto i seguenti dati:\n{summary}\n\nPremi 'Applica →' per inserirli nella fattura.")
                    self.after(0, lambda: self.apply_btn.configure(state="normal"))
                    self._last_ai_data = data
                else:
                    self.after(0, self._add_ai_msg,
                                "Non sono riuscito ad estrarre dati strutturati. Prova a essere più specifico.")

        except Exception as e:
            self.after(0, self._add_error, f"Errore: {e}")
        finally:
            self.after(0, lambda: self.send_btn.configure(state="normal", text="Invia ↑"))

    def _apply_last(self):
        if self._last_ai_data and self.on_apply:
            self.on_apply(self._last_ai_data)
            self._add_system_msg("✅ Dati applicati alla fattura corrente.")
            self.apply_btn.configure(state="disabled")

    # ── Chat display ──────────────────────────────────────────────────
    def _add_msg(self, prefix: str, text: str, tag: str):
        self.chat_box.configure(state="normal")
        self.chat_box._textbox.insert("end", f"{prefix}\n", tag)
        self.chat_box._textbox.insert("end", f"{text}\n\n")
        self.chat_box.configure(state="disabled")
        self.chat_box._textbox.see("end")

    def _add_user_msg(self, text: str):
        self._add_msg("Tu:", text, "user")

    def _add_ai_msg(self, text: str):
        self._add_msg("🤖 AI:", text, "ai")

    def _add_system_msg(self, text: str):
        self.chat_box.configure(state="normal")
        self.chat_box._textbox.insert("end", f"{text}\n\n", "system")
        self.chat_box.configure(state="disabled")

    def _add_error(self, text: str):
        self.chat_box.configure(state="normal")
        self.chat_box._textbox.insert("end", f"{text}\n\n", "error")
        self.chat_box.configure(state="disabled")
        self.chat_box._textbox.see("end")
