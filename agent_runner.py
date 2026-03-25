"""Single agent execution with streaming Claude API calls."""
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

import anthropic
import backoff


class AgentStatus(Enum):
    IDLE = "Bekliyor"
    WORKING = "Çalışıyor..."
    DONE = "Tamamlandı"
    ERROR = "Hata"


@dataclass
class AgentTask:
    agent_id: str
    role: str
    task: str
    system_prompt: str


@dataclass
class AgentRunner:
    task: AgentTask
    client: anthropic.Anthropic
    model: str
    max_tokens: int
    on_token: Callable[[str, str], None]       # (agent_id, token)
    on_status: Callable[[str, AgentStatus], None]  # (agent_id, status)
    on_done: Callable[[str, str], None]        # (agent_id, full_text)
    on_error: Callable[[str, str], None]       # (agent_id, error_msg)
    abort_event: threading.Event = field(default_factory=threading.Event)

    def run(self) -> None:
        self.on_status(self.task.agent_id, AgentStatus.WORKING)
        full_text = []
        try:
            self._stream_with_retry(full_text)
            if not self.abort_event.is_set():
                self.on_status(self.task.agent_id, AgentStatus.DONE)
                self.on_done(self.task.agent_id, "".join(full_text))
        except Exception as exc:
            self.on_status(self.task.agent_id, AgentStatus.ERROR)
            self.on_error(self.task.agent_id, str(exc))

    @backoff.on_exception(backoff.expo, anthropic.RateLimitError, max_tries=5)
    def _stream_with_retry(self, full_text: list) -> None:
        with self.client.messages.stream(
            model=self.model,
            max_tokens=self.max_tokens,
            system=self.task.system_prompt,
            messages=[{"role": "user", "content": self.task.task}],
        ) as stream:
            for text in stream.text_stream:
                if self.abort_event.is_set():
                    break
                full_text.append(text)
                self.on_token(self.task.agent_id, text)
