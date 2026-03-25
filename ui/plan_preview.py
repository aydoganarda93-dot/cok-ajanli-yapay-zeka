"""Plan preview modal: shows planned tasks (with agent assignments) before execution."""
from typing import Callable

import customtkinter as ctk

from models import ExecutionPlan, TaskDef


class PlanPreviewPanel(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        plan: ExecutionPlan,
        on_confirm: Callable[[ExecutionPlan], None],
        on_cancel: Callable,
    ):
        super().__init__(parent)
        self.title("Plan Önizleme — Onaylayın")
        self.geometry("760x580")
        self.minsize(600, 400)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        # Deep-copy task list so we can mutate without affecting the original
        self._tasks: list[TaskDef] = list(plan.tasks)
        self._agents = list(plan.agents)
        self._synthesis_hint = plan.synthesis_hint
        self._check_vars: list = []
        self._on_confirm = on_confirm
        self._on_cancel = on_cancel

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 4))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="🎯 CrewAI Plan Hazır",
            font=ctk.CTkFont(size=16, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")

        self._count_lbl = ctk.CTkLabel(
            header, text="", font=ctk.CTkFont(size=12), text_color="gray",
        )
        self._count_lbl.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            self,
            text="Görevleri etkinleştirin/devre dışı bırakın, sırasını değiştirin veya silin. "
                 "Manager ajan tüm süreci koordine edecek.",
            font=ctk.CTkFont(size=12), text_color="gray", wraplength=700,
        ).grid(row=0, column=0, padx=16, pady=(0, 4), sticky="s")

        # Scrollable task list
        self._scroll = ctk.CTkScrollableFrame(self, label_text="Görev Listesi")
        self._scroll.grid(row=1, column=0, sticky="nsew", padx=16, pady=4)
        self._scroll.grid_columnconfigure(2, weight=1)

        # Footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 16))
        footer.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            footer, text="⏹  İptal", width=130,
            fg_color="#E53935", hover_color="#B71C1C",
            command=self._cancel,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            footer, text="▶  Onayla ve Crew'ı Başlat", width=210,
            fg_color="#43A047", hover_color="#388E3C",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._confirm,
        ).grid(row=0, column=1, sticky="e")

        self._render_rows()

    def _render_rows(self) -> None:
        for w in self._scroll.winfo_children():
            w.destroy()
        self._check_vars.clear()

        agent_count = len({t.agent_id for t in self._tasks})
        self._count_lbl.configure(
            text=f"{len(self._tasks)} görev • {agent_count} ajan"
        )

        for idx, task in enumerate(self._tasks):
            self._render_row(idx, task)

    def _render_row(self, idx: int, task: TaskDef) -> None:
        row = ctk.CTkFrame(self._scroll, corner_radius=8)
        row.grid(row=idx, column=0, sticky="ew", padx=4, pady=3)
        row.grid_columnconfigure(2, weight=1)

        # Checkbox
        var = ctk.BooleanVar(value=True)
        self._check_vars.append(var)
        ctk.CTkCheckBox(row, text="", variable=var, width=28).grid(
            row=0, column=0, padx=(10, 4), pady=10
        )

        # Agent badge
        ctk.CTkLabel(
            row, text=task.agent_role,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#1E88E5", text_color="white",
            corner_radius=6, padx=8, pady=2, width=130, anchor="center",
        ).grid(row=0, column=1, padx=(0, 8), pady=10)

        # Task description (truncated)
        summary = task.description[:100] + ("..." if len(task.description) > 100 else "")
        ctk.CTkLabel(
            row, text=summary,
            font=ctk.CTkFont(size=12), anchor="w", wraplength=320,
        ).grid(row=0, column=2, sticky="w", pady=8)

        # Controls
        btn_frame = ctk.CTkFrame(row, fg_color="transparent")
        btn_frame.grid(row=0, column=3, padx=(4, 8), pady=8)

        ctk.CTkButton(
            btn_frame, text="↑", width=30, height=28,
            fg_color="transparent", border_width=1,
            command=lambda i=idx: self._move_up(i),
        ).pack(side="left", padx=2)
        ctk.CTkButton(
            btn_frame, text="↓", width=30, height=28,
            fg_color="transparent", border_width=1,
            command=lambda i=idx: self._move_down(i),
        ).pack(side="left", padx=2)
        ctk.CTkButton(
            btn_frame, text="🗑", width=30, height=28,
            fg_color="transparent", border_width=1, text_color="#E53935",
            command=lambda i=idx: self._delete_row(i),
        ).pack(side="left", padx=(4, 0))

    def _move_up(self, idx: int) -> None:
        if idx > 0:
            self._tasks[idx - 1], self._tasks[idx] = self._tasks[idx], self._tasks[idx - 1]
            self._render_rows()

    def _move_down(self, idx: int) -> None:
        if idx < len(self._tasks) - 1:
            self._tasks[idx], self._tasks[idx + 1] = self._tasks[idx + 1], self._tasks[idx]
            self._render_rows()

    def _delete_row(self, idx: int) -> None:
        del self._tasks[idx]
        self._render_rows()

    def _confirm(self) -> None:
        confirmed_tasks = [
            t for t, v in zip(self._tasks, self._check_vars) if v.get()
        ]
        # Rebuild plan with only the agents that have tasks remaining
        used_agent_ids = {t.agent_id for t in confirmed_tasks}
        confirmed_agents = [a for a in self._agents if a.agent_id in used_agent_ids]

        plan = ExecutionPlan(
            agents=confirmed_agents,
            tasks=confirmed_tasks,
            synthesis_hint=self._synthesis_hint,
        )
        self.destroy()
        self._on_confirm(plan)

    def _cancel(self) -> None:
        self.destroy()
        self._on_cancel()
