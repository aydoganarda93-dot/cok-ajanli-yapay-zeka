"""Living Office Canvas — visual agent workspace with animations.

Uses tkinter.Canvas (embedded in a CTkFrame) for maximum drawing flexibility.
"""
import math
import tkinter as tk
from typing import Optional

# ── State definitions ──────────────────────────────────────────────────────

class AgentState:
    IDLE      = "idle"
    THINKING  = "thinking"
    WORKING   = "working"
    REVIEWING = "reviewing"
    DONE      = "done"
    ERROR     = "error"

_STATE = {
    AgentState.IDLE:      {"label": "Bekliyor",    "emoji": "💤", "bg": "#111318", "border": "#3A3A4A", "hi": "#55556A", "dot": "#555"},
    AgentState.THINKING:  {"label": "Düşünüyor",   "emoji": "🤔", "bg": "#0A1628", "border": "#1565C0", "hi": "#42A5F5", "dot": "#1E88E5"},
    AgentState.WORKING:   {"label": "Çalışıyor",   "emoji": "⚡", "bg": "#1A0E00", "border": "#E65100", "hi": "#FF9800", "dot": "#FF6D00"},
    AgentState.REVIEWING: {"label": "İnceliyor",   "emoji": "🔍", "bg": "#120A20", "border": "#6A1B9A", "hi": "#AB47BC", "dot": "#8E24AA"},
    AgentState.DONE:      {"label": "Tamamlandı",  "emoji": "✅", "bg": "#081A10", "border": "#2E7D32", "hi": "#4CAF50", "dot": "#43A047"},
    AgentState.ERROR:     {"label": "Hata",         "emoji": "❌", "bg": "#1A0808", "border": "#B71C1C", "hi": "#EF5350", "dot": "#E53935"},
}

_ROLE_ICONS = {
    "master": "🏛", "mimar": "🏛", "manager": "🏛", "yönetici": "🏛",
    "planlayıcı": "🗺", "planner": "🗺",
    "qa": "🔬", "kalite": "🔬", "quality": "🔬",
    "backend": "⚙", "yazılım": "⚙", "geliştirici": "⚙",
    "frontend": "🎨", "tasarım": "🎨", "ui": "🎨", "ux": "🎨",
    "pazarla": "📣", "marketing": "📣",
    "veri": "📊", "data": "📊", "analiz": "📊",
    "seo": "🔍",
    "devops": "🚀", "altyapı": "🚀",
    "hukuk": "⚖", "legal": "⚖",
    "finans": "💰", "muhasebe": "💰",
    "içerik": "✍", "content": "✍",
    "araştırma": "🔭", "research": "🔭",
}

CARD_W, CARD_H = 154, 108
CARD_GAP_X, CARD_GAP_Y = 26, 22
COLS = 3


def _role_icon(role: str) -> str:
    r = role.lower()
    for k, v in _ROLE_ICONS.items():
        if k in r:
            return v
    return "🤖"


def _rounded_rect_points(x1, y1, x2, y2, r=12):
    return [
        x1+r, y1,  x2-r, y1,
        x2,   y1,  x2,   y1+r,
        x2,   y2-r, x2,  y2,
        x2-r, y2,  x1+r, y2,
        x1,   y2,  x1,   y2-r,
        x1,   y1+r, x1,  y1,
    ]


# ── Main widget ─────────────────────────────────────────────────────────────

class OfficeCanvas(tk.Canvas):
    """Self-contained living-office canvas. Drop it into any tkinter parent."""

    BG = "#0A0A12"

    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            bg=self.BG,
            highlightthickness=0,
            bd=0,
            **kwargs,
        )
        self._agents: dict = {}          # agent_id → info dict
        self._pulse_jobs: dict = {}      # agent_id → after-id
        self._grid_drawn = False
        self.bind("<Configure>", self._on_resize)

    # ── public API ─────────────────────────────────────────────────────────

    def add_agent(self, agent_id: str, role: str) -> None:
        if agent_id in self._agents:
            return
        idx = len(self._agents)
        self._agents[agent_id] = {
            "role": role,
            "idx": idx,
            "state": AgentState.IDLE,
            "x": 0, "y": 0,
            "items": {},
        }
        self._layout_all()

    def set_state(self, agent_id: str, state: str) -> None:
        if agent_id not in self._agents:
            return
        info = self._agents[agent_id]
        info["state"] = state
        self._redraw_card(agent_id)
        self._restart_pulse(agent_id)

    def animate_transfer(self, from_id: str, to_id: str) -> None:
        """Draw a glowing particle travelling from one agent card to another."""
        if from_id not in self._agents or to_id not in self._agents:
            return
        src = self._agents[from_id]
        dst = self._agents[to_id]
        sx, sy = src["x"], src["y"]
        ex, ey = dst["x"], dst["y"]
        # Guide line
        line = self.create_line(sx, sy, ex, ey, fill="#00E5FF", width=1,
                                dash=(5, 5), tags="transfer")
        # Particle
        dot = self.create_oval(sx-6, sy-6, sx+6, sy+6,
                               fill="#00E5FF", outline="#80FFFF", width=1,
                               tags="transfer")
        self._move_particle(dot, line, sx, sy, ex, ey, step=0, total=24)

    def clear(self) -> None:
        for job in self._pulse_jobs.values():
            try:
                self.after_cancel(job)
            except Exception:
                pass
        self._pulse_jobs.clear()
        self.delete("all")
        self._agents.clear()
        self._grid_drawn = False

    def set_all_done(self) -> None:
        for aid in list(self._agents):
            self.set_state(aid, AgentState.DONE)

    # ── layout ─────────────────────────────────────────────────────────────

    def _layout_all(self) -> None:
        """Recalculate every agent card's centre position and (re)draw."""
        n = len(self._agents)
        if n == 0:
            return

        w = max(self.winfo_width(), 400)
        h = max(self.winfo_height(), 300)

        cols = min(COLS, n)
        rows = math.ceil(n / cols)

        total_w = cols * CARD_W + (cols - 1) * CARD_GAP_X
        total_h = rows * CARD_H + (rows - 1) * CARD_GAP_Y

        ox = (w - total_w) / 2 + CARD_W / 2
        oy = max(60, (h - total_h) / 2) + CARD_H / 2

        for idx, (aid, info) in enumerate(self._agents.items()):
            col = idx % cols
            row = idx // cols
            info["x"] = ox + col * (CARD_W + CARD_GAP_X)
            info["y"] = oy + row * (CARD_H + CARD_GAP_Y)

        self._draw_background()
        for aid in self._agents:
            self._draw_card_full(aid)
            self._restart_pulse(aid)

    def _on_resize(self, _event=None) -> None:
        self.after(50, self._layout_all)  # debounce

    # ── drawing ─────────────────────────────────────────────────────────────

    def _draw_background(self) -> None:
        self.delete("bg")
        w = self.winfo_width() or 600
        h = self.winfo_height() or 400
        # Dot grid
        for gx in range(0, w + 30, 30):
            for gy in range(0, h + 30, 30):
                self.create_oval(gx-1, gy-1, gx+1, gy+1,
                                 fill="#1A1A2E", outline="", tags="bg")
        self.tag_lower("bg")

    def _draw_card_full(self, agent_id: str) -> None:
        """Delete old items and redraw the card from scratch."""
        info = self._agents[agent_id]
        # Remove old items
        for item in info["items"].values():
            self.delete(item)
        info["items"] = {}
        self._redraw_card(agent_id)

    def _redraw_card(self, agent_id: str) -> None:
        info = self._agents[agent_id]
        x, y = info["x"], info["y"]
        state = info["state"]
        role = info["role"]
        cfg = _STATE[state]

        x1, y1 = x - CARD_W/2, y - CARD_H/2
        x2, y2 = x + CARD_W/2, y + CARD_H/2
        items = info["items"]

        def _upd(key, create_fn, *args, **kw):
            if key in items:
                self.delete(items[key])
            items[key] = create_fn(*args, **kw)

        # Card body
        pts = _rounded_rect_points(x1, y1, x2, y2, r=12)
        _upd("body", self.create_polygon, pts, smooth=True,
             fill=cfg["bg"], outline=cfg["border"], width=2)

        # Icon
        icon = _role_icon(role)
        _upd("icon", self.create_text, x, y1+22,
             text=icon, font=("Segoe UI Emoji", 20), fill="white", anchor="center")

        # Role name (bold, white)
        short_role = role if len(role) <= 16 else role[:15] + "…"
        _upd("name", self.create_text, x, y1+48,
             text=short_role, font=("Segoe UI", 9, "bold"),
             fill="#E8E8F0", anchor="center")

        # Divider
        _upd("div", self.create_line, x1+14, y1+60, x2-14, y1+60,
             fill="#2A2A3A", width=1)

        # Status dot
        _upd("dot", self.create_oval,
             x-52, y1+68, x-42, y1+78,
             fill=cfg["dot"], outline="")

        # Status text
        _upd("status", self.create_text, x-16, y1+73,
             text=f"{cfg['emoji']} {cfg['label']}",
             font=("Segoe UI", 8), fill=cfg["hi"], anchor="center")

        # Outer glow (subtle rectangle)
        _upd("glow", self.create_polygon, pts, smooth=True,
             fill="", outline=cfg["border"], width=1,
             stipple="gray25")

    # ── pulse animation ──────────────────────────────────────────────────────

    def _restart_pulse(self, agent_id: str) -> None:
        if agent_id in self._pulse_jobs:
            try:
                self.after_cancel(self._pulse_jobs[agent_id])
            except Exception:
                pass
            del self._pulse_jobs[agent_id]

        state = self._agents[agent_id]["state"]
        if state in (AgentState.THINKING, AgentState.WORKING, AgentState.REVIEWING):
            cfg = _STATE[state]
            self._pulse(agent_id, cfg["border"], cfg["hi"], True)

    def _pulse(self, agent_id: str, c1: str, c2: str, hi: bool) -> None:
        if agent_id not in self._agents:
            return
        items = self._agents[agent_id]["items"]
        color = c2 if hi else c1
        try:
            self.itemconfig(items["body"], outline=color, width=2 if hi else 1)
            self.itemconfig(items["dot"], fill=color)
        except Exception:
            return
        job = self.after(480, lambda: self._pulse(agent_id, c1, c2, not hi))
        self._pulse_jobs[agent_id] = job

    # ── transfer particle ────────────────────────────────────────────────────

    def _move_particle(self, dot, line, sx, sy, ex, ey, step, total) -> None:
        if step >= total:
            try:
                self.delete(dot)
                self.delete(line)
            except Exception:
                pass
            return
        t = step / total
        # Ease in-out
        t_ease = t * t * (3 - 2 * t)
        cx = sx + (ex - sx) * t_ease
        cy = sy + (ey - sy) * t_ease
        try:
            self.coords(dot, cx-6, cy-6, cx+6, cy+6)
        except Exception:
            return
        self.after(42, lambda: self._move_particle(dot, line, sx, sy, ex, ey, step+1, total))
