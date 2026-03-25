"""Scrollable grid of agent cards, dynamically populated."""
import customtkinter as ctk

from ui.agent_card import AgentCard


class AgentGrid(ctk.CTkScrollableFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, label_text="Ajanlar", **kwargs)
        self._cards: dict[str, AgentCard] = {}
        self._count = 0
        self.grid_columnconfigure((0, 1), weight=1)

    def add_agent(self, agent_id: str, role: str) -> AgentCard:
        if agent_id in self._cards:
            return self._cards[agent_id]
        col = self._count % 2
        row = self._count // 2
        card = AgentCard(self, agent_id=agent_id, role=role)
        card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)
        self._cards[agent_id] = card
        self._count += 1
        return card

    def clear(self) -> None:
        for card in self._cards.values():
            card.destroy()
        self._cards.clear()
        self._count = 0

    def append_token(self, agent_id: str, text: str) -> None:
        if agent_id in self._cards:
            self._cards[agent_id].append_token(text)

    def set_working(self, agent_id: str) -> None:
        if agent_id in self._cards:
            self._cards[agent_id].set_working()

    def set_done(self, agent_id: str) -> None:
        if agent_id in self._cards:
            self._cards[agent_id].set_done()

    def set_error(self, agent_id: str) -> None:
        if agent_id in self._cards:
            self._cards[agent_id].set_error()

    def set_all_done(self) -> None:
        for card in self._cards.values():
            card.set_done()
