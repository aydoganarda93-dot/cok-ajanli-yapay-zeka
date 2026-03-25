"""Main application window — SaaS-style multi-agent orchestration with CrewAI."""
import threading
import tkinter as tk
from typing import Optional

import customtkinter as ctk

import agents_config
import config
from crew_builder import CrewRunner
from models import ExecutionPlan
from planner import Planner
from ui.agents_manager import AgentsManagerPanel
from ui.n8n_panel import N8nFactoryPanel
from ui.office_canvas import AgentState, OfficeCanvas
from ui.plan_preview import PlanPreviewPanel
from ui.prompt_panel import PromptPanel
from ui.settings_panel import SettingsPanel
from ui.synthesis_panel import SynthesisPanel
from ui.terminal_log import TerminalLog

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

_TOPBAR_H = 52


class AppWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Çok Ajanlı Yapay Zeka  ·  CrewAI")
        self.geometry("1400x900")
        self.minsize(1100, 700)

        self._crew: Optional[CrewRunner] = None
        self._plan: Optional[ExecutionPlan] = None

        self._build_layout()
        self._check_api_key()

    # ── layout ─────────────────────────────────────────────────────────────

    def _build_layout(self) -> None:
        # Root grid: topbar | content
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ── Topbar ──────────────────────────────────────────────────────
        topbar = ctk.CTkFrame(self, corner_radius=0, height=_TOPBAR_H,
                              fg_color="#0D1117")
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_columnconfigure(0, weight=1)
        topbar.grid_propagate(False)

        title_frame = ctk.CTkFrame(topbar, fg_color="transparent")
        title_frame.grid(row=0, column=0, sticky="w", padx=16)
        ctk.CTkLabel(
            title_frame,
            text="🤖  Çok Ajanlı Yapay Zeka",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left")
        ctk.CTkLabel(
            title_frame,
            text="  ·  CrewAI",
            font=ctk.CTkFont(size=13),
            text_color="#58A6FF",
        ).pack(side="left")

        # Status indicator
        self._status_lbl = ctk.CTkLabel(
            topbar, text="● Hazır",
            font=ctk.CTkFont(size=11),
            text_color="#3FB950",
        )
        self._status_lbl.grid(row=0, column=1, padx=20)

        btn_frame = ctk.CTkFrame(topbar, fg_color="transparent")
        btn_frame.grid(row=0, column=2, padx=(0, 12))

        for text, cmd in [("🏭 SaaS Fabrika", self._open_saas_factory),
                          ("👥 Ajanlar", self._open_agents_manager),
                          ("⚙  Ayarlar", self._open_settings)]:
            ctk.CTkButton(
                btn_frame, text=text, width=110, height=32,
                fg_color="transparent", border_width=1,
                font=ctk.CTkFont(size=12),
                command=cmd,
            ).pack(side="left", padx=4)

        # ── Content area ─────────────────────────────────────────────────
        content = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        content.grid(row=1, column=0, sticky="nsew")

        # 2 columns: left (prompt) | right (office + terminal stacked)
        content.grid_columnconfigure(0, weight=1, minsize=300)
        content.grid_columnconfigure(1, weight=4)
        content.grid_rowconfigure(0, weight=2)   # office / prompt top
        content.grid_rowconfigure(1, weight=1)   # terminal / prompt bottom
        content.grid_rowconfigure(2, weight=1)   # synthesis full width

        # Left column: prompt panel spans rows 0+1
        self._prompt_panel = PromptPanel(
            content, on_run=self._on_run, on_stop=self._on_stop,
        )
        self._prompt_panel.grid(row=0, column=0, rowspan=2, sticky="nsew",
                                padx=(10, 5), pady=(10, 5))

        # Right top: Office Canvas
        office_wrapper = ctk.CTkFrame(content, corner_radius=10, fg_color="#0A0A12")
        office_wrapper.grid(row=0, column=1, sticky="nsew", padx=(5, 10), pady=(10, 4))
        office_wrapper.grid_columnconfigure(0, weight=1)
        office_wrapper.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            office_wrapper,
            text="🏢  Canlı Ajan Ofisi",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#58A6FF",
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=12, pady=(8, 4))

        self._office = OfficeCanvas(office_wrapper)
        self._office.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 4))

        # Right bottom: Terminal log
        self._terminal = TerminalLog(content)
        self._terminal.grid(row=1, column=1, sticky="nsew",
                            padx=(5, 10), pady=(4, 4))

        # Full width bottom: Synthesis
        self._synthesis = SynthesisPanel(content)
        self._synthesis.grid(row=2, column=0, columnspan=2, sticky="nsew",
                             padx=10, pady=(4, 10))

    # ── helpers ─────────────────────────────────────────────────────────────

    def _log(self, msg: str) -> None:
        self._terminal.append(msg)

    def _set_status(self, text: str, color: str = "#3FB950") -> None:
        self._status_lbl.configure(text=f"● {text}", text_color=color)

    def _office_state(self, agent_id: str, state: str) -> None:
        self.after(0, lambda: self._office.set_state(agent_id, state))

    # ── settings ────────────────────────────────────────────────────────────

    def _check_api_key(self) -> None:
        try:
            config.get_api_key()
        except ValueError:
            self.after(300, self._open_settings)

    def _open_settings(self) -> None:
        SettingsPanel(self, on_save=lambda _k, _m: None)

    def _open_saas_factory(self) -> None:
        N8nFactoryPanel(self)

    def _open_agents_manager(self) -> None:
        AgentsManagerPanel(self)

    # ── run flow ─────────────────────────────────────────────────────────────

    def _on_run(self, prompt: str) -> None:
        try:
            cfg = config.load()
            config.get_api_key()
        except ValueError as e:
            self._show_error(str(e))
            return

        # Reset UI
        self._office.clear()
        self._synthesis.clear()
        self._terminal.clear()
        self._prompt_panel.set_running(True)
        self._set_status("Planlıyor…", "#E3B341")

        api_key = cfg["api_key"]
        model = cfg["model"]
        max_tokens = cfg["max_tokens"]
        serper_key = cfg.get("serper_key", "")
        custom = agents_config.enabled_agents()

        # Add planner card to office
        self._office.add_agent("planner", "Planlayıcı")
        self._office.set_state("planner", AgentState.THINKING)
        self._log("Planlayıcı ajan çalışıyor — proje analiz ediliyor…")

        def run_planner():
            planner = Planner(api_key, model, max_tokens)
            try:
                plan = planner.plan(
                    user_prompt=prompt,
                    custom_agents=custom,
                    on_token=lambda t: self.after(
                        0, lambda t=t: self._terminal.append_raw(t, "default")
                    ),
                )
                self.after(0, lambda: self._office.set_state("planner", AgentState.DONE))
                self.after(0, lambda: self._on_plan_ready(plan, prompt, cfg))
            except Exception as exc:
                self.after(0, lambda: self._office.set_state("planner", AgentState.ERROR))
                self.after(0, lambda: self._log(f"Planlayıcı hatası: {exc}"))
                self.after(0, lambda: self._prompt_panel.set_running(False))
                self.after(0, lambda: self._set_status("Hata", "#F85149"))

        threading.Thread(target=run_planner, daemon=True).start()

    def _on_plan_ready(self, plan: ExecutionPlan, prompt: str, cfg: dict) -> None:
        self._plan = plan
        self._set_status(f"Plan hazır — {len(plan.agents)} ajan, {len(plan.tasks)} görev", "#58A6FF")

        def on_confirm(confirmed: ExecutionPlan) -> None:
            if not confirmed.tasks:
                self._prompt_panel.set_running(False)
                self._set_status("İptal edildi", "#8B949E")
                return
            self._start_crew(confirmed, prompt, cfg)

        def on_cancel() -> None:
            self._prompt_panel.set_running(False)
            self._set_status("Hazır", "#3FB950")

        PlanPreviewPanel(self, plan=plan, on_confirm=on_confirm, on_cancel=on_cancel)

    def _start_crew(self, plan: ExecutionPlan, prompt: str, cfg: dict) -> None:
        # Add all agent cards to the office
        for adef in plan.agents:
            self._office.add_agent(adef.agent_id, adef.role)

        # Manager card
        self._office.add_agent("manager_ajan", "Manager Ajan")
        self._office.set_state("manager_ajan", AgentState.WORKING)

        self._set_status(f"Çalışıyor — {len(plan.agents)} ajan aktif", "#FF9800")
        self._log(f"CrewAI başlatıldı — {len(plan.agents)} ajan, {len(plan.tasks)} görev")

        def _after(fn):
            return lambda *a: self.after(0, lambda: fn(*a))

        self._crew = CrewRunner(
            model=cfg["model"],
            api_key=cfg["api_key"],
            max_tokens=cfg["max_tokens"],
            serper_key=cfg.get("serper_key", ""),
            on_log=_after(self._log),
            on_agent_thinking=lambda aid: self._office_state(aid, AgentState.THINKING),
            on_agent_working=lambda aid: self._office_state(aid, AgentState.WORKING),
            on_agent_reviewing=lambda aid: self._office_state(aid, AgentState.REVIEWING),
            on_agent_done=lambda aid: self._office_state(aid, AgentState.DONE),
            on_agent_error=lambda aid: self._office_state(aid, AgentState.ERROR),
            on_transfer=lambda f, t: self.after(
                0, lambda: self._office.animate_transfer(f, t)
            ),
            on_finished=_after(self._on_crew_finished),
            on_error=_after(self._on_crew_error),
        )
        self._crew.run_in_thread(plan, prompt)

    # ── crew callbacks ────────────────────────────────────────────────────────

    def _on_crew_finished(self, result: str) -> None:
        self._office.set_all_done()
        self._synthesis.stream_token(result)
        self._synthesis.set_complete()
        self._prompt_panel.set_running(False)
        self._set_status("Tamamlandı ✓", "#3FB950")
        self._log("✅ Tüm görevler tamamlandı. Final rapor hazır.")

    def _on_crew_error(self, error: str) -> None:
        self._office.set_state("manager_ajan", AgentState.ERROR)
        self._synthesis.stream_token(f"**❌ Hata:**\n\n```\n{error}\n```")
        self._synthesis.set_complete()
        self._prompt_panel.set_running(False)
        self._set_status("Hata ✗", "#F85149")
        self._log(f"❌ Hata: {error[:300]}")

    def _on_stop(self) -> None:
        if self._crew:
            self._crew.abort()
        self._prompt_panel.set_running(False)
        self._set_status("Durduruldu", "#8B949E")
        self._log("⏹  Kullanıcı tarafından durduruldu.")

    def _show_error(self, msg: str) -> None:
        import tkinter.messagebox as mb
        mb.showerror("Hata", msg)
