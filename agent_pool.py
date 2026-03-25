"""AgentPool: manages all agent threads, tracks completion, triggers synthesis."""
import threading
from typing import Callable

import anthropic
import httpx

from agent_runner import AgentRunner, AgentStatus, AgentTask


def make_client(api_key: str) -> anthropic.Anthropic:
    http_client = httpx.Client(
        limits=httpx.Limits(max_connections=120, max_keepalive_connections=20)
    )
    return anthropic.Anthropic(api_key=api_key, http_client=http_client)


class AgentPool:
    def __init__(
        self,
        tasks: list[AgentTask],
        client: anthropic.Anthropic,
        model: str,
        max_tokens: int,
        on_token: Callable[[str, str], None],
        on_status: Callable[[str, AgentStatus], None],
        on_agent_done: Callable[[str, str], None],
        on_all_done: Callable[[dict], None],
        on_error: Callable[[str, str], None],
    ):
        self.tasks = tasks[:100]  # Hard cap
        self.client = client
        self.model = model
        self.max_tokens = max_tokens
        self.on_token = on_token
        self.on_status = on_status
        self.on_agent_done_cb = on_agent_done
        self.on_all_done = on_all_done
        self.on_error = on_error

        self._results: dict[str, str] = {}
        self._lock = threading.Lock()
        self._abort_event = threading.Event()
        self._threads: list[threading.Thread] = []

    def start(self) -> None:
        for task in self.tasks:
            runner = AgentRunner(
                task=task,
                client=self.client,
                model=self.model,
                max_tokens=self.max_tokens,
                on_token=self.on_token,
                on_status=self.on_status,
                on_done=self._agent_done,
                on_error=self.on_error,
                abort_event=self._abort_event,
            )
            t = threading.Thread(target=runner.run, daemon=True)
            self._threads.append(t)
            t.start()

    def abort(self) -> None:
        self._abort_event.set()

    def _agent_done(self, agent_id: str, text: str) -> None:
        self.on_agent_done_cb(agent_id, text)
        with self._lock:
            self._results[agent_id] = text
            all_done = len(self._results) == len(self.tasks)
        if all_done:
            self.on_all_done(dict(self._results))
