"""Agent library management panel: add/edit/delete/toggle custom agent templates."""
import customtkinter as ctk

import agents_config


class AgentsManagerPanel(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Ajan Kitaplığı")
        self.geometry("740x560")
        self.minsize(600, 400)
        self.grab_set()

        self._agents: list = agents_config.load_agents()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header, text="👥 Ajan Kitaplığı",
            font=ctk.CTkFont(size=16, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            header, text="+ Yeni Ajan Ekle", width=160,
            fg_color="#43A047", hover_color="#388E3C",
            command=lambda: self._open_edit(None),
        ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            self,
            text="Etkin ajanlar her çalıştırmada CrewAI Manager'a zorunlu ajan olarak iletilir.",
            font=ctk.CTkFont(size=11), text_color="gray",
        ).grid(row=0, column=0, padx=16, pady=(0, 4), sticky="s")

        # Scrollable list
        self._scroll = ctk.CTkScrollableFrame(self, label_text="")
        self._scroll.grid(row=1, column=0, sticky="nsew", padx=16, pady=4)
        self._scroll.grid_columnconfigure(0, weight=1)

        # Footer
        ctk.CTkButton(
            self, text="Kapat", width=120,
            fg_color="transparent", border_width=1,
            command=self.destroy,
        ).grid(row=2, column=0, pady=(4, 12))

        self._refresh_list()

    def _refresh_list(self) -> None:
        for w in self._scroll.winfo_children():
            w.destroy()

        if not self._agents:
            ctk.CTkLabel(
                self._scroll,
                text='Henüz kayıtlı ajan yok.\n"+ Yeni Ajan Ekle" ile başlayın.',
                text_color="gray", font=ctk.CTkFont(size=13),
            ).grid(row=0, column=0, pady=40)
            return

        for idx, agent in enumerate(self._agents):
            self._render_row(idx, agent)

    def _render_row(self, idx: int, agent: dict) -> None:
        row_frame = ctk.CTkFrame(self._scroll, corner_radius=8)
        row_frame.grid(row=idx, column=0, sticky="ew", padx=4, pady=4)
        row_frame.grid_columnconfigure(1, weight=1)

        switch_var = ctk.IntVar(value=1 if agent.get("enabled", True) else 0)
        ctk.CTkSwitch(
            row_frame, text="", variable=switch_var, width=46,
            command=lambda i=idx, v=switch_var: self._toggle(i, v),
        ).grid(row=0, column=0, padx=(10, 6), pady=10)

        info = ctk.CTkFrame(row_frame, fg_color="transparent")
        info.grid(row=0, column=1, sticky="ew", pady=8)

        name = agent.get("name", "?")
        goal = agent.get("goal") or agent.get("role_description", "")
        ctk.CTkLabel(
            info, text=name, font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).pack(anchor="w")
        if goal:
            ctk.CTkLabel(
                info, text=goal[:90] + ("..." if len(goal) > 90 else ""),
                font=ctk.CTkFont(size=11), text_color="gray", anchor="w",
            ).pack(anchor="w")

        ctk.CTkButton(
            row_frame, text="Düzenle", width=80,
            fg_color="transparent", border_width=1,
            command=lambda i=idx: self._open_edit(i),
        ).grid(row=0, column=2, padx=6, pady=10)

        ctk.CTkButton(
            row_frame, text="Sil", width=60,
            fg_color="#E53935", hover_color="#B71C1C",
            command=lambda i=idx: self._delete(i),
        ).grid(row=0, column=3, padx=(0, 10), pady=10)

    def _toggle(self, idx: int, var: ctk.IntVar) -> None:
        self._agents[idx]["enabled"] = bool(var.get())
        agents_config.save_agents(self._agents)

    def _delete(self, idx: int) -> None:
        import tkinter.messagebox as mb
        name = self._agents[idx].get("name", "bu ajanı")
        if mb.askyesno("Sil", f'"{name}" silinsin mi?', parent=self):
            del self._agents[idx]
            agents_config.save_agents(self._agents)
            self._refresh_list()

    def _open_edit(self, idx) -> None:
        agent = self._agents[idx] if idx is not None else None
        _AgentEditDialog(
            self, agent=agent,
            on_save=lambda n, g, b: self._save_agent(
                agent["id"] if agent else None, n, g, b
            ),
        )

    def _save_agent(self, original_id, name: str, goal: str, backstory: str) -> None:
        if original_id is None:
            new = agents_config.make_agent(name, goal, backstory)
            self._agents.append(new)
        else:
            for a in self._agents:
                if a["id"] == original_id:
                    a.update({"name": name, "goal": goal, "backstory": backstory,
                               "role_description": goal})  # keep old field for compat
                    break
        agents_config.save_agents(self._agents)
        self._refresh_list()


class _AgentEditDialog(ctk.CTkToplevel):
    def __init__(self, parent, agent: dict | None, on_save):
        super().__init__(parent)
        is_new = agent is None
        self.title("Yeni Ajan" if is_new else "Ajanı Düzenle")
        self.geometry("580x520")
        self.resizable(True, True)
        self.grab_set()
        self._on_save = on_save

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # Name
        ctk.CTkLabel(self, text="Ajan Adı / Rolü:", anchor="w").grid(
            row=0, column=0, padx=16, pady=(16, 4), sticky="w"
        )
        self._name = ctk.CTkEntry(self, placeholder_text="Örn: Hukukçu, Pazarlamacı")
        self._name.grid(row=0, column=1, padx=(0, 16), pady=(16, 4), sticky="ew")
        if agent:
            self._name.insert(0, agent.get("name", ""))

        # Goal
        ctk.CTkLabel(self, text="Hedef (Goal):", anchor="w").grid(
            row=1, column=0, padx=16, pady=4, sticky="w"
        )
        self._goal = ctk.CTkEntry(
            self, placeholder_text="Bu ajanın ulaşmak istediği hedef"
        )
        self._goal.grid(row=1, column=1, padx=(0, 16), pady=4, sticky="ew")
        if agent:
            goal_val = agent.get("goal") or agent.get("role_description", "")
            self._goal.insert(0, goal_val)

        # Backstory label
        ctk.CTkLabel(self, text="Arka Plan\n(Backstory):", anchor="nw").grid(
            row=2, column=0, padx=16, pady=(8, 4), sticky="nw"
        )
        ctk.CTkLabel(
            self,
            text="Kim olduğunu, deneyimini ve uzmanlığını anlat. "
                 "CrewAI bunu ajanın 'kişiliği' olarak kullanır.",
            font=ctk.CTkFont(size=11), text_color="gray",
            wraplength=380, anchor="w",
        ).grid(row=3, column=0, columnspan=2, padx=16, sticky="w")

        self._backstory = ctk.CTkTextbox(self, wrap="word", font=ctk.CTkFont(size=12))
        self._backstory.grid(row=4, column=0, columnspan=2, sticky="nsew", padx=16, pady=(4, 8))

        default_bs = (
            "Sen deneyimli bir [ROL] uzmanısın. "
            "Alanında 10+ yıllık deneyime sahipsin ve "
            "verilen görevleri profesyonel, kapsamlı biçimde tamamlarsın."
        )
        if agent:
            bs = agent.get("backstory") or agent.get("system_prompt", default_bs)
            self._backstory.insert("1.0", bs)
        else:
            self._backstory.insert("1.0", default_bs)

        ctk.CTkButton(
            self, text="Kaydet", height=38,
            fg_color="#1E88E5", hover_color="#1565C0",
            command=self._save,
        ).grid(row=5, column=0, columnspan=2, padx=16, pady=(0, 16), sticky="ew")

    def _save(self) -> None:
        import tkinter.messagebox as mb
        name = self._name.get().strip()
        goal = self._goal.get().strip()
        backstory = self._backstory.get("1.0", "end").strip()
        if not name:
            mb.showwarning("Eksik Alan", "Ajan adı boş olamaz.", parent=self)
            return
        self.destroy()
        self._on_save(name, goal, backstory)
