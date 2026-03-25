"""Hacker-style terminal log panel with timestamp, color-coding, and filtering."""
import time
import tkinter as tk
import tkinter.ttk as ttk

import customtkinter as ctk

_PALETTE = {
    "sep":     "#58A6FF",   # blue  — separators
    "done":    "#3FB950",   # green — success
    "fail":    "#F85149",   # red   — errors / FAIL
    "qa":      "#D2A8FF",   # purple — QA messages
    "step":    "#79C0FF",   # light blue — agent steps
    "warn":    "#E3B341",   # amber — warnings / FAIL
    "cmd":     "#FFA657",   # orange — actions/commands
    "default": "#8B949E",   # gray  — generic
    "bright":  "#E6EDF3",   # white — highlights
}


def _detect_tag(text: str) -> str:
    t = text.strip()
    if t.startswith("═") or t.startswith("─"):
        return "sep"
    if "VERDICT: PASS" in t or "✅" in t or "Tamamlandı" in t:
        return "done"
    if "VERDICT: FAIL" in t or "❌" in t or "FAIL" in t or "Hata" in t:
        return "fail"
    if "🔬" in t or "QA" in t or "Kalite" in t or "İnceliyor" in t:
        return "qa"
    if "🔄" in t or "Düzeltme" in t:
        return "warn"
    if t.startswith("  →") or t.startswith("→"):
        return "step"
    if "CrewAI" in t or "Crew" in t or "başlat" in t.lower():
        return "cmd"
    if t.startswith("[") and "]" in t:
        return "cmd"
    return "default"


class TerminalLog(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, corner_radius=10, **kwargs)
        self._paused = False
        self._line_count = 0

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ── Header ──────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 2))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr, text="🖥  Terminal Log",
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._line_lbl = ctk.CTkLabel(
            hdr, text="0 satır",
            font=ctk.CTkFont(size=10), text_color="#555",
        )
        self._line_lbl.grid(row=0, column=1, padx=6)

        self._pause_btn = ctk.CTkButton(
            hdr, text="⏸", width=32, height=24,
            fg_color="transparent", border_width=1,
            font=ctk.CTkFont(size=11),
            command=self._toggle_pause,
        )
        self._pause_btn.grid(row=0, column=2, padx=2)

        ctk.CTkButton(
            hdr, text="🗑", width=32, height=24,
            fg_color="transparent", border_width=1,
            font=ctk.CTkFont(size=11),
            command=self.clear,
        ).grid(row=0, column=3, padx=(0, 0))

        # ── Text box ─────────────────────────────────────────────────────
        outer = tk.Frame(self, bg="#0D1117")
        outer.grid(row=1, column=0, sticky="nsew", padx=8, pady=(2, 8))
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(0, weight=1)

        self._box = tk.Text(
            outer,
            wrap="word",
            state="disabled",
            bg="#0D1117",
            fg=_PALETTE["default"],
            insertbackground="#58A6FF",
            selectbackground="#1F6FEB",
            font=("Consolas", 10),
            relief="flat",
            bd=0,
            padx=6,
            pady=4,
        )
        self._box.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(outer, orient="vertical", command=self._box.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self._box.configure(yscrollcommand=vsb.set)

        # Configure color tags
        for tag, color in _PALETTE.items():
            self._box.tag_configure(tag, foreground=color)
        self._box.tag_configure("ts", foreground="#3D444D")        # timestamps
        self._box.tag_configure("sep", foreground=_PALETTE["sep"], font=("Consolas", 10, "bold"))
        self._box.tag_configure("bright", foreground=_PALETTE["bright"], font=("Consolas", 10, "bold"))

    # ── public API ─────────────────────────────────────────────────────────

    def append(self, text: str) -> None:
        """Append a log line (call from main thread via after())."""
        if self._paused:
            return
        tag = _detect_tag(text)
        ts = time.strftime("%H:%M:%S")
        self._box.configure(state="normal")
        self._box.insert("end", f"[{ts}] ", "ts")
        self._box.insert("end", text + "\n", tag)
        self._box.see("end")
        self._box.configure(state="disabled")
        self._line_count += 1
        self._line_lbl.configure(text=f"{self._line_count} satır")

    def append_raw(self, text: str, tag: str = "default") -> None:
        """Append without timestamp (for streaming agent tokens)."""
        if self._paused:
            return
        self._box.configure(state="normal")
        self._box.insert("end", text, tag)
        self._box.see("end")
        self._box.configure(state="disabled")

    def clear(self) -> None:
        self._box.configure(state="normal")
        self._box.delete("1.0", "end")
        self._box.configure(state="disabled")
        self._line_count = 0
        self._line_lbl.configure(text="0 satır")

    # ── internal ───────────────────────────────────────────────────────────

    def _toggle_pause(self) -> None:
        self._paused = not self._paused
        self._pause_btn.configure(text="▶" if self._paused else "⏸")
