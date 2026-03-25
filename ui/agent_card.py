"""Agent card widget: shows role name, animated status badge, and streaming text output."""
import customtkinter as ctk

ROLE_ICONS = {
    "orkestratör": "🎯", "planlayıcı": "🎯",
    "pazarlamacı": "📣", "pazarlama": "📣",
    "backend": "⚙️", "yazılım": "⚙️", "geliştirici": "⚙️",
    "frontend": "🎨", "tasarım": "🎨", "ui": "🎨",
    "görsel": "🖼️", "grafik": "🖼️",
    "seo": "🔍", "arama": "🔍",
    "devops": "🚀", "altyapı": "🚀",
    "veri": "📊", "analiz": "📊",
    "hukuk": "⚖️", "hukukçu": "⚖️",
    "finans": "💰", "muhasebe": "💰",
    "sentez": "📋", "raporlama": "📋",
    "müdür": "👔", "manager": "👔", "yönetici": "👔",
    "araştırma": "🔬", "içerik": "✍️",
}

_PULSE_COLORS = ["#1565C0", "#1976D2", "#1E88E5", "#42A5F5", "#1E88E5", "#1976D2"]


def _icon_for_role(role: str) -> str:
    r = role.lower()
    for key, icon in ROLE_ICONS.items():
        if key in r:
            return icon
    return "🤖"


class AgentCard(ctk.CTkFrame):
    def __init__(self, parent, agent_id: str, role: str, **kwargs):
        super().__init__(parent, corner_radius=10, border_width=1, **kwargs)
        self.agent_id = agent_id
        self.role = role
        self._pulse_idx = 0
        self._pulse_job = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        header.grid_columnconfigure(0, weight=1)

        icon = _icon_for_role(role)
        ctk.CTkLabel(
            header, text=f"{icon} {role}",
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._badge = ctk.CTkLabel(
            header, text="⏳ Bekliyor",
            font=ctk.CTkFont(size=11),
            fg_color="#424242", text_color="white",
            corner_radius=8, padx=8, pady=2,
        )
        self._badge.grid(row=0, column=1, sticky="e", padx=(4, 0))

        # Text output
        self._textbox = ctk.CTkTextbox(
            self, wrap="word", state="disabled",
            font=ctk.CTkFont(size=12), height=150,
        )
        self._textbox.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    # ------------------------------------------------------------------ public

    def append_token(self, text: str) -> None:
        """Append streaming text. Call from main thread."""
        self._textbox.configure(state="normal")
        self._textbox.insert("end", text)
        self._textbox.see("end")
        self._textbox.configure(state="disabled")

    def set_working(self) -> None:
        """Start pulsing animation."""
        self._badge.configure(text="⚡ Görev Başında")
        self._start_pulse()

    def set_done(self) -> None:
        self._stop_pulse()
        self._badge.configure(text="✅ Tamamlandı", fg_color="#2E7D32")

    def set_idle(self) -> None:
        self._stop_pulse()
        self._badge.configure(text="⏳ Bekliyor", fg_color="#424242")

    def set_error(self) -> None:
        self._stop_pulse()
        self._badge.configure(text="❌ Hata", fg_color="#C62828")

    # ------------------------------------------------------------------ animation

    def _start_pulse(self) -> None:
        self._stop_pulse()
        self._pulse()

    def _pulse(self) -> None:
        try:
            color = _PULSE_COLORS[self._pulse_idx % len(_PULSE_COLORS)]
            self._badge.configure(fg_color=color)
            self._pulse_idx += 1
            self._pulse_job = self.after(400, self._pulse)
        except Exception:
            pass  # Widget may have been destroyed

    def _stop_pulse(self) -> None:
        if self._pulse_job:
            try:
                self.after_cancel(self._pulse_job)
            except Exception:
                pass
            self._pulse_job = None
