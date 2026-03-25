"""Planner: makes a single LLM call to produce a CrewAI-compatible agent/task plan."""
import json
from typing import Callable

import anthropic
import backoff

try:
    import json_repair
    HAS_JSON_REPAIR = True
except ImportError:
    HAS_JSON_REPAIR = False

from models import AgentDef, ExecutionPlan, TaskDef

PLANNER_SYSTEM = """Sen bir proje yöneticisi yapay zekasın. Kullanıcı sana bir proje tanımı verir.
SADECE aşağıdaki JSON formatında cevap ver, başka hiçbir şey yazma:

{
  "agents": [
    {
      "id": "benzersiz_kucuk_harf_id",
      "role": "Ajanın rolü (Türkçe, kısa)",
      "goal": "Bu ajanın hedefi — ne yapmak istiyor (1-2 cümle)",
      "backstory": "Ajanın arka planı — kim olduğu, deneyimi, uzmanlığı (2-3 cümle)"
    }
  ],
  "tasks": [
    {
      "id": "gorev_id",
      "agent_id": "hangi_ajan",
      "description": "Görevin detaylı açıklaması — ne yapılacak, hangi bağlamda, hangi araçlar kullanılabilir",
      "expected_output": "Bu görevden beklenen çıktı — format, içerik, uzunluk"
    }
  ],
  "synthesis_hint": "Final raporu nasıl oluşturulacağına dair kısa not"
}

Kurallar:
- Sadece gerekli ajanları oluştur (maksimum 8 ajan, maksimum 12 görev)
- Her ajan en az 1 görev alsın
- Görev açıklamaları çok detaylı olsun (ajan ne yapacağını tam bilsin)
- Ajanlar internet araması ve dosya okuma/yazma araçlarına erişebilir, bunu görevlerde belirt
- Görsel ajan için: DALL-E/Midjourney için hazır prompt'lar üret
- Türkçe yaz"""


class PlannerError(Exception):
    pass


class Planner:
    def __init__(self, api_key: str, model: str, max_tokens: int):
        # Planner uses raw Anthropic SDK (before CrewAI takes over)
        # Strip anthropic/ prefix for the SDK
        sdk_model = model.replace("anthropic/", "")
        self._client = anthropic.Anthropic(api_key=api_key)
        self._model = sdk_model
        self._max_tokens = max_tokens

    def plan(
        self,
        user_prompt: str,
        custom_agents: list,
        on_token: Callable[[str], None],
    ) -> ExecutionPlan:
        system = PLANNER_SYSTEM
        if custom_agents:
            system += _build_custom_agents_section(custom_agents)

        raw = self._call(user_prompt, system, on_token)
        return self._parse(raw)

    @backoff.on_exception(backoff.expo, anthropic.RateLimitError, max_tries=5)
    def _call(self, prompt: str, system: str, on_token: Callable[[str], None]) -> str:
        full = []
        with self._client.messages.stream(
            model=self._model,
            max_tokens=self._max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,  # type: ignore[call-arg]
        ) as stream:
            for text in stream.text_stream:
                full.append(text)
                on_token(text)
        return "".join(full)

    def _parse(self, raw: str) -> ExecutionPlan:
        text = raw.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1]) if len(lines) > 2 else text

        data = None
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            if HAS_JSON_REPAIR:
                repaired = json_repair.repair_json(text, return_objects=True)
                if isinstance(repaired, dict):
                    data = repaired

        if not data or "agents" not in data:
            raise PlannerError(f"Plan oluşturulamadı. Ham çıktı:\n{raw[:400]}")

        agents = [
            AgentDef(
                agent_id=a["id"],
                role=a["role"],
                goal=a.get("goal", a["role"]),
                backstory=a.get("backstory", "Deneyimli bir uzman."),
            )
            for a in data["agents"]
        ]

        # Always ensure a QA agent exists
        qa_ids = {a.agent_id for a in agents if "qa" in a.agent_id or "kalite" in a.role.lower()}
        if not qa_ids:
            agents.append(AgentDef(
                agent_id="qa_kontrol",
                role="Kalite Kontrol",
                goal="Diğer ajanların çıktılarını titizlikle denetle, "
                     "eksikleri tespit et ve kalite standartlarını sağla",
                backstory="15 yıllık yazılım ve ürün geliştirme deneyimine sahip "
                          "bir kalite kontrol uzmanısın. Çıktıları eleştirel gözle "
                          "değerlendirip 'PASS' veya 'FAIL + düzeltme listesi' kararı verirsin.",
            ))
            qa_ids = {"qa_kontrol"}

        tasks = [
            TaskDef(
                task_id=t["id"],
                agent_id=t["agent_id"],
                agent_role=next(
                    (a.role for a in agents if a.agent_id == t["agent_id"]), t["agent_id"]
                ),
                description=t["description"],
                expected_output=t.get("expected_output", "Detaylı rapor"),
            )
            for t in data.get("tasks", [])
        ]

        # Add QA review task at the end if not already present
        qa_agent_id = next(iter(qa_ids))
        has_qa_task = any(t.agent_id == qa_agent_id for t in tasks)
        if not has_qa_task and tasks:
            tasks.append(TaskDef(
                task_id="qa_degerlendirme",
                agent_id=qa_agent_id,
                agent_role="Kalite Kontrol",
                description=(
                    "Tüm ajanların çıktılarını incele. "
                    "Her çıktının kullanıcı isteğini karşılayıp karşılamadığını değerlendir. "
                    "Eğer yeterliyse 'VERDICT: PASS' yaz. "
                    "Eğer eksik veya yetersiz kısımlar varsa 'VERDICT: FAIL' yaz ve "
                    "her sorun için 'ISSUE: [ajan_id] - [sorun açıklaması]' formatında listele."
                ),
                expected_output=(
                    "VERDICT: PASS veya FAIL\n"
                    "ISSUE: [varsa sorunlar listesi]\n"
                    "SUMMARY: Kalite değerlendirme özeti"
                ),
            ))

        return ExecutionPlan(
            agents=agents,
            tasks=tasks,
            synthesis_hint=data.get("synthesis_hint", ""),
        )


def _build_custom_agents_section(agents: list) -> str:
    lines = [
        "\n\n--- ZORUNLU AJANLAR ---",
        "Aşağıdaki ajanları planına MUTLAKA dahil et. "
        "id ve role değerlerini tam olarak koru:",
    ]
    for a in agents:
        goal = a.get("goal") or a.get("role_description", "")
        backstory = a.get("backstory") or a.get("system_prompt", "")
        lines.append(
            f'- id: "{a["id"]}", role: "{a["name"]}", '
            f'goal: "{goal[:100]}", backstory: "{backstory[:150]}..."'
        )
    return "\n".join(lines)
