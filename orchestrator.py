"""Orchestrator: analyzes user prompt and produces a structured agent task plan."""
import json
from typing import Callable

import anthropic
import backoff

try:
    import json_repair
    HAS_JSON_REPAIR = True
except ImportError:
    HAS_JSON_REPAIR = False

ORCHESTRATOR_SYSTEM = """Sen bir proje yöneticisi yapay zekasın. Kullanıcı sana bir proje veya görev açıklaması verir.
Aşağıdaki JSON formatında görev planı üret. SADECE JSON döndür, başka hiçbir şey yazma, açıklama ekleme.

{
  "agents": [
    {
      "id": "benzersiz_kucuk_harf_id",
      "role": "Ajanın rol adı (Türkçe, örn: Pazarlamacı)",
      "task": "Bu ajana verilecek açık, detaylı görev tanımı (Türkçe)",
      "system_prompt": "Bu ajan için Claude'a gönderilecek sistem promptu (Türkçe, rolü ve beklentileri detaylı anlat)"
    }
  ],
  "synthesis_instructions": "Tüm ajan çıktılarını nasıl birleştireceğine dair notlar (Türkçe)"
}

Kurallar:
- Sadece gerçekten gerekli ajanları oluştur (maksimum 100)
- Her ajanın id'si benzersiz ve boşluksuz olmalı (örn: pazarlamaci, backend_dev)
- Ajanlar paralel çalışacak, birbirinin çıktısına bağlı olmamalı
- Her sistem promptu o rolü detaylı tanımlamalı (deneyimli uzman gibi davran)
- Görsel Üretici ajan DALL-E/Midjourney için detaylı prompt'lar üretmeli, gerçek görsel üretemez"""

SYNTHESIS_SYSTEM = """Sen bir sentez uzmanısın. Birden fazla uzman ajanın çıktısı sana verilecek.
Bunları kapsamlı, tutarlı ve kullanıcı dostu bir final rapor halinde birleştir.
Türkçe yaz. Markdown formatı kullan. Her bölümü başlıkla ayır.
Sonunda "## Sonraki Adımlar" başlığı altında öneriler sun."""


class OrchestratorError(Exception):
    pass


def _build_custom_agents_section(agents: list) -> str:
    lines = [
        "\n\n--- ZORUNLU AJANLAR ---",
        "Aşağıdaki ajanları planına MUTLAKA dahil et. "
        "id ve role değerlerini tam olarak koru, task alanını göreve uygun doldur:",
    ]
    for a in agents:
        prompt_preview = a.get("system_prompt", "")[:150]
        lines.append(
            f'- id: "{a["id"]}", role: "{a["name"]}", sistem_promptu: "{prompt_preview}..."'
        )
    return "\n".join(lines)


class OrchestratorAgent:
    def __init__(self, client: anthropic.Anthropic, model: str, max_tokens: int):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens

    def plan(
        self,
        user_prompt: str,
        on_token: Callable[[str], None],
        custom_agents: list | None = None,
    ) -> dict:
        system = ORCHESTRATOR_SYSTEM
        if custom_agents:
            system = system + _build_custom_agents_section(custom_agents)
        raw = self._call_with_retry(user_prompt, on_token, system)
        return self._parse(raw)

    @backoff.on_exception(backoff.expo, anthropic.RateLimitError, max_tries=5)
    def _call_with_retry(self, prompt: str, on_token: Callable[[str], None], system: str) -> str:
        full = []
        with self.client.messages.stream(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,  # type: ignore[call-arg]
        ) as stream:
            for text in stream.text_stream:
                full.append(text)
                on_token(text)
        return "".join(full)

    def _parse(self, raw: str) -> dict:
        # Strip markdown code fences if present
        text = raw.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            if HAS_JSON_REPAIR:
                result = json_repair.repair_json(text, return_objects=True)
                if isinstance(result, dict) and "agents" in result:
                    return result
            raise OrchestratorError(
                f"Orkestratör geçerli JSON üretemedi. Ham çıktı:\n{raw[:500]}"
            )

    def synthesize(
        self,
        results: dict[str, str],
        synthesis_instructions: str,
        on_token: Callable[[str], None],
    ) -> str:
        content = synthesis_instructions + "\n\n"
        for agent_id, text in results.items():
            content += f"### {agent_id} Çıktısı:\n{text}\n\n"
        return self._synthesize_with_retry(content, on_token)

    @backoff.on_exception(backoff.expo, anthropic.RateLimitError, max_tries=5)
    def _synthesize_with_retry(self, content: str, on_token: Callable[[str], None]) -> str:
        full = []
        with self.client.messages.stream(
            model=self.model,
            max_tokens=self.max_tokens,
            system=SYNTHESIS_SYSTEM,
            messages=[{"role": "user", "content": content}],
        ) as stream:
            for text in stream.text_stream:
                full.append(text)
                on_token(text)
        return "".join(full)
