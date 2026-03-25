"""File tree widget: extracts code blocks from agent output and shows them in a tree.

Extraction rules:
  - ```lang\\ncode\\n```  → stored as file.<ext>
  - Lines like "# File: foo.py" preceding a code block → use as filename
  - ZIP export bundles all extracted files.
"""
import io
import re
import zipfile
import tkinter as tk
import tkinter.ttk as ttk
import tkinter.filedialog as fd
from pathlib import Path

import customtkinter as ctk

# Language → extension map
_EXT = {
    "python": "py", "py": "py",
    "javascript": "js", "js": "js", "typescript": "ts", "ts": "ts",
    "html": "html", "css": "css",
    "json": "json", "yaml": "yaml", "yml": "yaml",
    "bash": "sh", "shell": "sh", "sh": "sh",
    "sql": "sql",
    "go": "go", "rust": "rs", "java": "java", "cpp": "cpp", "c": "c",
    "markdown": "md", "md": "md",
    "dockerfile": "dockerfile", "docker": "dockerfile",
    "text": "txt", "txt": "txt",
}
_ICON = {
    "py": "🐍", "js": "📜", "ts": "📘", "html": "🌐", "css": "🎨",
    "json": "📋", "yaml": "⚙", "sh": "💻", "sql": "🗄",
    "go": "🔵", "rs": "🦀", "java": "☕", "md": "📝",
    "dockerfile": "🐳", "txt": "📄",
}
_CODE_RE = re.compile(r'```(\w*)\n(.*?)```', re.DOTALL)
_FILE_HINT_RE = re.compile(r'(?:#+\s*(?:File|Dosya|file):\s*|// ?)([^\s]+\.\w+)', re.IGNORECASE)


def extract_files(text: str) -> dict[str, str]:
    """Return {filename: content} from markdown code blocks in *text*."""
    files: dict[str, str] = {}
    counters: dict[str, int] = {}

    lines = text.split("\n")
    for i, match in enumerate(_CODE_RE.finditer(text)):
        lang_raw = (match.group(1) or "text").lower().strip()
        code = match.group(2).rstrip()
        if not code.strip():
            continue

        ext = _EXT.get(lang_raw, lang_raw or "txt")

        # Look for filename hint in the preceding 3 lines of original text
        start_pos = match.start()
        preceding = text[max(0, start_pos - 200): start_pos]
        hint_match = _FILE_HINT_RE.search(preceding)
        if hint_match:
            fname = hint_match.group(1)
        else:
            cnt = counters.get(ext, 1)
            counters[ext] = cnt + 1
            fname = f"output_{cnt}.{ext}" if cnt > 1 else f"main.{ext}"

        # Avoid collisions
        base, dot_ext = (fname.rsplit(".", 1) + [""])[:2]
        original = fname
        n = 1
        while fname in files:
            fname = f"{base}_{n}.{dot_ext}" if dot_ext else f"{base}_{n}"
            n += 1

        files[fname] = code

    return files


class FileTreePanel(ctk.CTkFrame):
    """Dark file-tree panel with extracted code files and ZIP export."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, corner_radius=10, **kwargs)
        self._files: dict[str, str] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr, text="📁 Üretilen Dosyalar",
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._export_btn = ctk.CTkButton(
            hdr, text="⬇ ZIP İndir", width=110, height=26,
            fg_color="#1E88E5", hover_color="#1565C0",
            font=ctk.CTkFont(size=11),
            state="disabled",
            command=self._export_zip,
        )
        self._export_btn.grid(row=0, column=1, sticky="e")

        # ttk Treeview (styled dark)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Dark.Treeview",
                        background="#0D1117",
                        foreground="#C9D1D9",
                        fieldbackground="#0D1117",
                        borderwidth=0,
                        font=("Consolas", 10))
        style.configure("Dark.Treeview.Heading",
                        background="#161B22",
                        foreground="#8B949E",
                        borderwidth=0)
        style.map("Dark.Treeview",
                  background=[("selected", "#1F6FEB")],
                  foreground=[("selected", "white")])

        frame = tk.Frame(self, bg="#0D1117")
        frame.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(0, weight=1)

        self._tree = ttk.Treeview(frame, style="Dark.Treeview",
                                  show="tree", selectmode="browse")
        self._tree.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self._tree.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self._tree.configure(yscrollcommand=vsb.set)

        # Preview on double-click
        self._tree.bind("<Double-1>", self._on_dbl_click)

        self._placeholder_id: Optional[str] = None
        self._show_placeholder()

    # ── public API ─────────────────────────────────────────────────────────

    def load_text(self, text: str) -> None:
        """Extract code blocks from *text* and populate the tree."""
        self._files = extract_files(text)
        self._rebuild_tree()

    def clear(self) -> None:
        self._files = {}
        for item in self._tree.get_children():
            self._tree.delete(item)
        self._export_btn.configure(state="disabled")
        self._show_placeholder()

    # ── internal ───────────────────────────────────────────────────────────

    def _show_placeholder(self) -> None:
        for item in self._tree.get_children():
            self._tree.delete(item)
        self._tree.insert("", "end", text="  (henüz dosya yok)", iid="placeholder")

    def _rebuild_tree(self) -> None:
        for item in self._tree.get_children():
            self._tree.delete(item)

        if not self._files:
            self._show_placeholder()
            self._export_btn.configure(state="disabled")
            return

        root_id = self._tree.insert(
            "", "end", text="📦 proje_ciktisi", iid="root", open=True
        )
        for fname, content in self._files.items():
            ext = fname.rsplit(".", 1)[-1] if "." in fname else "txt"
            icon = _ICON.get(ext, "📄")
            lines = content.count("\n") + 1
            label = f"{icon} {fname}  ({lines} satır)"
            self._tree.insert(root_id, "end", text=label, iid=fname)

        self._export_btn.configure(state="normal")

    def _on_dbl_click(self, _event) -> None:
        sel = self._tree.focus()
        if sel not in self._files:
            return
        self._preview(sel, self._files[sel])

    def _preview(self, fname: str, content: str) -> None:
        win = tk.Toplevel(self)
        win.title(f"📄 {fname}")
        win.geometry("800x560")
        win.configure(bg="#0D1117")

        txt = tk.Text(win, wrap="none", bg="#0D1117", fg="#C9D1D9",
                      insertbackground="white", font=("Consolas", 11),
                      relief="flat", bd=0)
        txt.pack(fill="both", expand=True, padx=8, pady=8)
        txt.insert("1.0", content)
        txt.configure(state="disabled")

        vsb = ttk.Scrollbar(txt, orient="vertical", command=txt.yview)
        vsb.pack(side="right", fill="y")
        txt.configure(yscrollcommand=vsb.set)

    def _export_zip(self) -> None:
        if not self._files:
            return
        path = fd.asksaveasfilename(
            defaultextension=".zip",
            filetypes=[("ZIP arşivi", "*.zip"), ("Tümü", "*.*")],
            title="Dosyaları ZIP olarak kaydet",
        )
        if not path:
            return
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for fname, content in self._files.items():
                zf.writestr(fname, content)
        with open(path, "wb") as f:
            f.write(buf.getvalue())


# Avoid NameError in type hint above
from typing import Optional
