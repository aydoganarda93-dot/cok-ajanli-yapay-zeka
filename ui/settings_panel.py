"""Settings modal: API keys + model selection."""
import customtkinter as ctk

import config

MODELS = [
    "anthropic/claude-sonnet-4-6",
    "anthropic/claude-opus-4-6",
    "anthropic/claude-haiku-4-5-20251001",
]


class SettingsPanel(ctk.CTkToplevel):
    def __init__(self, parent, on_save=None):
        super().__init__(parent)
        self.title("Ayarlar")
        self.geometry("520x360")
        self.resizable(False, False)
        self.grab_set()
        self.on_save = on_save

        cfg = config.load()
        self.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self, text="⚙️  Ayarlar",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=20, pady=(16, 12), sticky="w")

        # Anthropic key
        ctk.CTkLabel(self, text="Anthropic API Anahtarı:", anchor="w").grid(
            row=1, column=0, padx=20, pady=6, sticky="w"
        )
        self._key = ctk.CTkEntry(self, show="*", placeholder_text="sk-ant-…", width=300)
        self._key.grid(row=1, column=1, padx=(0, 20), pady=6, sticky="ew")
        if cfg.get("api_key"):
            self._key.insert(0, cfg["api_key"])

        # Model
        ctk.CTkLabel(self, text="Model:", anchor="w").grid(
            row=2, column=0, padx=20, pady=6, sticky="w"
        )
        self._model = ctk.StringVar(value=cfg.get("model", MODELS[0]))
        ctk.CTkOptionMenu(self, values=MODELS, variable=self._model).grid(
            row=2, column=1, padx=(0, 20), pady=6, sticky="ew"
        )

        # Serper key
        ctk.CTkLabel(self, text="Serper API Anahtarı:", anchor="w").grid(
            row=3, column=0, padx=20, pady=6, sticky="w"
        )
        self._serper = ctk.CTkEntry(self, show="*", placeholder_text="(isteğe bağlı — internet araması için)", width=300)
        self._serper.grid(row=3, column=1, padx=(0, 20), pady=6, sticky="ew")
        if cfg.get("serper_key"):
            self._serper.insert(0, cfg["serper_key"])

        # Help text
        ctk.CTkLabel(
            self,
            text="• Anthropic: platform.anthropic.com\n"
                 "• Serper (ücretsiz): serper.dev  →  ajanlar internet araması yapabilir",
            font=ctk.CTkFont(size=11), text_color="gray",
            justify="left", anchor="w",
        ).grid(row=4, column=0, columnspan=2, padx=20, pady=(4, 12), sticky="w")

        ctk.CTkButton(
            self, text="Kaydet", height=38,
            fg_color="#1E88E5", hover_color="#1565C0",
            command=self._save,
        ).grid(row=5, column=0, columnspan=2, padx=20, pady=(0, 16), sticky="ew")

    def _save(self) -> None:
        key = self._key.get().strip()
        model = self._model.get()
        serper = self._serper.get().strip()
        config.save({"api_key": key, "model": model, "serper_key": serper})
        if self.on_save:
            self.on_save(key, model)
        self.destroy()
