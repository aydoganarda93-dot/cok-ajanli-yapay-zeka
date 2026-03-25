"""Final synthesis panel — markdown output + file tree side panel."""
import tkinter.filedialog as fd

import customtkinter as ctk

from ui.file_tree import FileTreePanel


class SynthesisPanel(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, corner_radius=10, **kwargs)
        self._full_text = ""

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ── Left: markdown report ─────────────────────────────────────
        left = ctk.CTkFrame(self, fg_color="transparent")
        left.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(8, 4), pady=8)
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(left, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr, text="📋 Final Rapor",
            font=ctk.CTkFont(size=14, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._export_md_btn = ctk.CTkButton(
            hdr, text="⬇ .md İndir", width=110, height=28,
            fg_color="#43A047", hover_color="#388E3C",
            font=ctk.CTkFont(size=11),
            state="disabled",
            command=self._export_md,
        )
        self._export_md_btn.grid(row=0, column=1, padx=(6, 0))

        self._textbox = ctk.CTkTextbox(
            left, wrap="word", state="disabled",
            font=ctk.CTkFont(size=12),
        )
        self._textbox.grid(row=1, column=0, sticky="nsew", pady=(6, 0))

        # ── Right: file tree ──────────────────────────────────────────
        self._file_tree = FileTreePanel(self)
        self._file_tree.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(4, 8), pady=8)

    # ── public API ─────────────────────────────────────────────────────────

    def stream_token(self, text: str) -> None:
        self._full_text += text
        self._textbox.configure(state="normal")
        self._textbox.insert("end", text)
        self._textbox.see("end")
        self._textbox.configure(state="disabled")

    def set_complete(self) -> None:
        self._export_md_btn.configure(state="normal")
        # Extract files from output and populate tree
        if self._full_text:
            self._file_tree.load_text(self._full_text)

    def clear(self) -> None:
        self._full_text = ""
        self._textbox.configure(state="normal")
        self._textbox.delete("1.0", "end")
        self._textbox.configure(state="disabled")
        self._export_md_btn.configure(state="disabled")
        self._file_tree.clear()

    # ── internal ───────────────────────────────────────────────────────────

    def _export_md(self) -> None:
        path = fd.asksaveasfilename(
            defaultextension=".md",
            filetypes=[("Markdown", "*.md"), ("Metin", "*.txt"), ("Tümü", "*.*")],
            title="Final Raporu Kaydet",
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._full_text)
