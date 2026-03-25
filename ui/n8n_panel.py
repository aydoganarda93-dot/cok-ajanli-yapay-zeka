"""SaaS Factory Panel — n8n integration UI.

Shows the daily SaaS generation status, project history,
and allows manual triggering of the SaaS Generator workflow.
"""
import threading
import tkinter as tk
import tkinter.ttk as ttk
from datetime import datetime
from typing import Callable

import customtkinter as ctk

import config
import n8n_client


class N8nFactoryPanel(ctk.CTkToplevel):
    """Full-screen SaaS Factory control panel (opens as modal window)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("🏭  SaaS Factory — n8n Otomasyonu")
        self.geometry("1100x700")
        self.minsize(900, 600)
        self.grab_set()

        self._generating = False
        self._build_ui()
        self._check_n8n_status()
        self._load_history()

    # ── UI Build ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ── Header ────────────────────────────────────────────────────────
        hdr = ctk.CTkFrame(self, fg_color="#0D1117", corner_radius=0, height=56)
        hdr.grid(row=0, column=0, sticky="ew")
        hdr.grid_columnconfigure(1, weight=1)
        hdr.grid_propagate(False)

        ctk.CTkLabel(
            hdr, text="🏭  Micro-SaaS Factory",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, padx=20, pady=12, sticky="w")

        self._status_lbl = ctk.CTkLabel(
            hdr, text="● n8n kontrol ediliyor...",
            font=ctk.CTkFont(size=11), text_color="#8B949E",
        )
        self._status_lbl.grid(row=0, column=1, padx=10, sticky="w")

        self._stats_lbl = ctk.CTkLabel(
            hdr, text="",
            font=ctk.CTkFont(size=11), text_color="#58A6FF",
        )
        self._stats_lbl.grid(row=0, column=2, padx=20, sticky="e")

        # ── Main content ──────────────────────────────────────────────────
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=12, pady=12)
        content.grid_columnconfigure(0, weight=2)
        content.grid_columnconfigure(1, weight=3)
        content.grid_rowconfigure(0, weight=1)

        # LEFT: Manual generator
        self._build_generator_panel(content)

        # RIGHT: Project history
        self._build_history_panel(content)

    def _build_generator_panel(self, parent):
        frame = ctk.CTkFrame(parent, corner_radius=10, fg_color="#0D1117")
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame, text="⚡ Manuel Üretim",
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=16, pady=(14, 4), sticky="w")

        ctk.CTkLabel(
            frame,
            text="İsteğe bağlı konu girebilirsin.\nBoş bırakırsan AI trendlere göre seçer.",
            font=ctk.CTkFont(size=11), text_color="#8B949E",
            justify="left", anchor="w",
        ).grid(row=1, column=0, padx=16, pady=(0, 8), sticky="w")

        ctk.CTkLabel(frame, text="Konu (opsiyonel):", anchor="w").grid(
            row=2, column=0, padx=16, pady=(4, 2), sticky="w"
        )
        self._topic_entry = ctk.CTkEntry(
            frame, placeholder_text="örn: freelancer araçları, HR tech, fintech...",
            height=36,
        )
        self._topic_entry.grid(row=3, column=0, padx=16, pady=(0, 12), sticky="ew")

        self._gen_btn = ctk.CTkButton(
            frame, text="🚀  SaaS Üret",
            height=42,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#1E88E5", hover_color="#1565C0",
            command=self._on_generate,
        )
        self._gen_btn.grid(row=4, column=0, padx=16, pady=(0, 8), sticky="ew")

        self._open_n8n_btn = ctk.CTkButton(
            frame, text="🌐  n8n Arayüzünü Aç",
            height=32,
            font=ctk.CTkFont(size=11),
            fg_color="transparent", border_width=1,
            border_color="#30363D",
            command=lambda: __import__("subprocess").Popen(
                ["start", "", "http://localhost:5678"], shell=True
            ),
        )
        self._open_n8n_btn.grid(row=5, column=0, padx=16, pady=(0, 16), sticky="ew")

        # Progress / result area
        ctk.CTkLabel(
            frame, text="📋 Son Üretim Logu:",
            font=ctk.CTkFont(size=12), anchor="w",
        ).grid(row=6, column=0, padx=16, pady=(4, 4), sticky="w")

        frame.grid_rowconfigure(7, weight=1)
        self._log_box = ctk.CTkTextbox(
            frame, state="disabled",
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#010409",
        )
        self._log_box.grid(row=7, column=0, padx=16, pady=(0, 16), sticky="nsew")

        # Schedule info
        info = ctk.CTkFrame(frame, fg_color="#161B22", corner_radius=6)
        info.grid(row=8, column=0, padx=16, pady=(0, 16), sticky="ew")
        ctk.CTkLabel(
            info,
            text="⏰  Otomatik Zamanlama: Her gün saat 10:00'da çalışır\n"
                 "📁  Çıktı klasörü: C:\\Users\\benme\\saas_factory\\output",
            font=ctk.CTkFont(size=10), text_color="#8B949E",
            justify="left", anchor="w",
        ).pack(padx=12, pady=8, anchor="w")

    def _build_history_panel(self, parent):
        frame = ctk.CTkFrame(parent, corner_radius=10, fg_color="#0D1117")
        frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)

        hdr = ctk.CTkFrame(frame, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        hdr.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hdr, text="📦 Üretilen SaaS Projeleri",
            font=ctk.CTkFont(size=14, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            hdr, text="🔄 Yenile", width=80, height=28,
            font=ctk.CTkFont(size=11),
            fg_color="transparent", border_width=1, border_color="#30363D",
            command=self._load_history,
        ).grid(row=0, column=1)

        # Treeview with dark style
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Factory.Treeview",
            background="#010409", foreground="#E6EDF3",
            fieldbackground="#010409", rowheight=30,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Factory.Treeview.Heading",
            background="#161B22", foreground="#8B949E",
            font=("Segoe UI", 10, "bold"),
        )
        style.map("Factory.Treeview", background=[("selected", "#1F6FEB")])

        tree_frame = tk.Frame(frame, bg="#010409")
        tree_frame.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 8))
        tree_frame.grid_columnconfigure(0, weight=1)
        tree_frame.grid_rowconfigure(0, weight=1)

        self._tree = ttk.Treeview(
            tree_frame,
            columns=("tarih", "proje", "puan", "gelir", "dosyalar"),
            show="headings",
            style="Factory.Treeview",
        )
        self._tree.heading("tarih", text="Tarih")
        self._tree.heading("proje", text="Proje Adı")
        self._tree.heading("puan", text="Puan")
        self._tree.heading("gelir", text="Gelir Modeli")
        self._tree.heading("dosyalar", text="Dosyalar")

        self._tree.column("tarih", width=90, minwidth=80)
        self._tree.column("proje", width=200, minwidth=150)
        self._tree.column("puan", width=55, minwidth=50, anchor="center")
        self._tree.column("gelir", width=160, minwidth=120)
        self._tree.column("dosyalar", width=60, minwidth=50, anchor="center")

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        self._tree.bind("<Double-1>", self._on_tree_double_click)

        # Bottom: detail panel
        self._detail = ctk.CTkTextbox(
            frame, height=120, state="disabled",
            font=ctk.CTkFont(family="Consolas", size=10),
            fg_color="#010409",
        )
        self._detail.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 8))

        btn_row = ctk.CTkFrame(frame, fg_color="transparent")
        btn_row.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 16))

        ctk.CTkButton(
            btn_row, text="📁 Klasörü Aç", width=130, height=32,
            fg_color="#43A047", hover_color="#388E3C",
            font=ctk.CTkFont(size=11),
            command=self._open_selected_folder,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            btn_row, text="🌐 Landing Page'i Aç", width=150, height=32,
            fg_color="#7B1FA2", hover_color="#6A1B9A",
            font=ctk.CTkFont(size=11),
            command=self._open_selected_landing,
        ).pack(side="left")

    # ── Logic ────────────────────────────────────────────────────────────────

    def _check_n8n_status(self):
        def _check():
            ok = n8n_client.is_n8n_running()
            if ok:
                wfs = n8n_client.get_workflows()
                active = sum(1 for w in wfs if w.get("active"))
                self.after(0, lambda: self._status_lbl.configure(
                    text=f"● n8n çalışıyor  •  {len(wfs)} workflow  •  {active} aktif",
                    text_color="#3FB950",
                ))
            else:
                self.after(0, lambda: self._status_lbl.configure(
                    text="● n8n çalışmıyor — baslat_n8n.bat'ı çalıştır",
                    text_color="#F85149",
                ))

        threading.Thread(target=_check, daemon=True).start()

    def _load_history(self):
        log = n8n_client.load_factory_log()
        self._tree.delete(*self._tree.get_children())
        for entry in log:
            files_count = len(entry.get("files", []))
            score = entry.get("score", "?")
            score_str = f"⭐ {score}" if score else "?"
            gelir = str(entry.get("gelir_modeli", ""))[:40]
            self._tree.insert(
                "", "end",
                values=(
                    entry.get("date", "?"),
                    entry.get("idea_name", entry.get("project_name", "?")),
                    score_str,
                    gelir,
                    f"📄 {files_count}",
                ),
                tags=(entry.get("project_dir", ""),),
            )
        self._stats_lbl.configure(
            text=f"Toplam: {len(log)} SaaS üretildi"
        )

    def _on_generate(self):
        if self._generating:
            return
        self._generating = True
        self._gen_btn.configure(state="disabled", text="⏳ Üretiliyor...")
        topic = self._topic_entry.get().strip()

        try:
            cfg = config.load()
            api_key = cfg.get("api_key", "")
        except Exception:
            api_key = ""

        self._log("🚀 SaaS üretimi başlatıldı...")
        if topic:
            self._log(f"📌 Konu: {topic}")
        self._log("⏳ Bu işlem 2-5 dakika sürebilir...\n")

        def on_result(result):
            self._generating = False
            self.after(0, self._gen_btn.configure, {"state": "normal", "text": "🚀  SaaS Üret"})
            idea_name = result.get("idea_name", "?")
            project_dir = result.get("project_dir", "?")
            files = result.get("files", [])
            score = result.get("score", "?")
            slogan = result.get("slogan", "")

            self.after(0, lambda: self._log(
                f"✅ Tamamlandı!\n"
                f"📦 Proje: {idea_name}\n"
                f"💬 Slogan: {slogan}\n"
                f"⭐ Puan: {score}/10\n"
                f"📄 Dosyalar: {', '.join(files)}\n"
                f"📁 Klasör: {project_dir}"
            ))
            self.after(200, self._load_history)

        def on_error(err):
            self._generating = False
            self.after(0, self._gen_btn.configure, {"state": "normal", "text": "🚀  SaaS Üret"})
            self.after(0, lambda: self._log(f"❌ Hata: {err}"))

        n8n_client.trigger_manual_generation(
            topic=topic,
            anthropic_key=api_key,
            on_result=on_result,
            on_error=on_error,
        )

    def _log(self, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self._log_box.configure(state="normal")
        self._log_box.insert("end", f"[{ts}] {msg}\n")
        self._log_box.see("end")
        self._log_box.configure(state="disabled")

    def _get_selected_dir(self) -> str:
        sel = self._tree.selection()
        if not sel:
            return ""
        tags = self._tree.item(sel[0], "tags")
        return tags[0] if tags else ""

    def _on_tree_double_click(self, event):
        sel = self._tree.selection()
        if not sel:
            return
        vals = self._tree.item(sel[0], "values")
        tags = self._tree.item(sel[0], "tags")
        project_dir = tags[0] if tags else ""

        # Show details
        detail_text = (
            f"Tarih:    {vals[0]}\n"
            f"Proje:    {vals[1]}\n"
            f"Puan:     {vals[2]}\n"
            f"Gelir:    {vals[3]}\n"
            f"Dosyalar: {vals[4]}\n"
            f"Klasör:   {project_dir}"
        )
        self._detail.configure(state="normal")
        self._detail.delete("1.0", "end")
        self._detail.insert("1.0", detail_text)
        self._detail.configure(state="disabled")

    def _open_selected_folder(self):
        d = self._get_selected_dir()
        if d:
            n8n_client.open_project_folder(d)

    def _open_selected_landing(self):
        import os
        import subprocess
        d = self._get_selected_dir()
        if d:
            html_path = os.path.join(d, "index.html")
            if os.path.exists(html_path):
                subprocess.Popen(["start", "", html_path], shell=True)
