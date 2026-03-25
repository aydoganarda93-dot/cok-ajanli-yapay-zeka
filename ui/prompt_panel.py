"""Prompt input panel with run/stop buttons."""
from typing import Callable

import customtkinter as ctk


class PromptPanel(ctk.CTkFrame):
    def __init__(self, parent, on_run: Callable[[str], None], on_stop: Callable, **kwargs):
        super().__init__(parent, corner_radius=10, **kwargs)
        self.on_run = on_run
        self.on_stop = on_stop

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            self, text="Projenizi Tanımlayın",
            font=ctk.CTkFont(size=14, weight="bold"), anchor="w"
        ).grid(row=0, column=0, columnspan=3, padx=10, pady=(10, 4), sticky="w")

        self._textbox = ctk.CTkTextbox(
            self, wrap="word", font=ctk.CTkFont(size=13), height=110,
        )
        self._textbox.grid(row=1, column=0, columnspan=3, padx=10, pady=(0, 8), sticky="nsew")
        self._textbox.insert(
            "1.0",
            "Örnek: Bir restoran için müşteri sadakat mobil uygulaması oluştur. "
            "iOS ve Android destekli olsun, puan sistemi ve ödül mekanizması bulunsun."
        )
        self._textbox.bind("<FocusIn>", self._clear_placeholder)

        self._run_btn = ctk.CTkButton(
            self, text="▶  Çalıştır", command=self._run,
            fg_color="#1E88E5", hover_color="#1565C0",
            font=ctk.CTkFont(size=13, weight="bold"), height=38,
        )
        self._run_btn.grid(row=2, column=0, padx=(10, 4), pady=(0, 10), sticky="ew")

        self._stop_btn = ctk.CTkButton(
            self, text="⏹  Durdur", command=on_stop,
            fg_color="#E53935", hover_color="#B71C1C",
            font=ctk.CTkFont(size=13), height=38,
            state="disabled",
        )
        self._stop_btn.grid(row=2, column=1, padx=4, pady=(0, 10), sticky="ew")

        self._placeholder_active = True

    def _clear_placeholder(self, _event=None) -> None:
        if self._placeholder_active:
            self._textbox.delete("1.0", "end")
            self._placeholder_active = False

    def _run(self) -> None:
        prompt = self._textbox.get("1.0", "end").strip()
        if not prompt or self._placeholder_active:
            return
        self.on_run(prompt)

    def set_running(self, running: bool) -> None:
        self._run_btn.configure(state="disabled" if running else "normal")
        self._stop_btn.configure(state="normal" if running else "disabled")
