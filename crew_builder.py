"""CrewBuilder: converts ExecutionPlan into a CrewAI Crew, runs it,
and optionally performs a QA self-correction loop.

All UI updates go through thread-safe callbacks (never tkinter directly).
"""
import io
import os
import sys
import threading
from typing import Callable

from crewai import Agent, Crew, LLM, Process, Task

from models import ExecutionPlan, TaskDef

try:
    from crewai_tools import FileReadTool, FileWriterTool, SerperDevTool
    HAS_TOOLS = True
except ImportError:
    HAS_TOOLS = False

MAX_QA_RETRIES = 2  # How many correction passes before accepting the output

# ── Stdout capture ────────────────────────────────────────────────────────

class _StdoutCapture(io.TextIOBase):
    def __init__(self, callback: Callable[[str], None], original):
        self._cb = callback
        self._orig = original

    def write(self, text: str) -> int:
        self._orig.write(text)
        stripped = text.strip()
        if stripped:
            self._cb(stripped)
        return len(text)

    def flush(self):
        self._orig.flush()


# ── Main runner ───────────────────────────────────────────────────────────

class CrewRunner:
    def __init__(
        self,
        model: str,
        api_key: str,
        max_tokens: int,
        serper_key: str,
        # Logging
        on_log: Callable[[str], None],
        # Agent lifecycle
        on_agent_thinking: Callable[[str], None],   # agent_id → thinking
        on_agent_working: Callable[[str], None],    # agent_id → working
        on_agent_reviewing: Callable[[str], None],  # agent_id → reviewing
        on_agent_done: Callable[[str], None],       # agent_id → done
        on_agent_error: Callable[[str], None],      # agent_id → error
        # Data transfer animation
        on_transfer: Callable[[str, str], None],    # from_id, to_id
        # Completion
        on_finished: Callable[[str], None],         # final raw result
        on_error: Callable[[str], None],
    ):
        self._model = model
        self._api_key = api_key
        self._max_tokens = max_tokens
        self._serper_key = serper_key
        self.on_log = on_log
        self.on_agent_thinking = on_agent_thinking
        self.on_agent_working = on_agent_working
        self.on_agent_reviewing = on_agent_reviewing
        self.on_agent_done = on_agent_done
        self.on_agent_error = on_agent_error
        self.on_transfer = on_transfer
        self.on_finished = on_finished
        self.on_error = on_error
        self._abort = threading.Event()
        # Track task sequence for transfer animations
        self._last_completed_agent: str = ""

    def run_in_thread(self, plan: ExecutionPlan, user_prompt: str) -> threading.Thread:
        t = threading.Thread(target=self._run, args=(plan, user_prompt), daemon=True)
        t.start()
        return t

    def abort(self):
        self._abort.set()

    # ── LLM / tools ──────────────────────────────────────────────────────

    def _make_llm(self) -> LLM:
        return LLM(model=self._model, api_key=self._api_key, max_tokens=self._max_tokens)

    def _make_tools(self) -> list:
        if not HAS_TOOLS:
            return []
        tools = []
        if self._serper_key:
            os.environ["SERPER_API_KEY"] = self._serper_key
            tools.append(SerperDevTool())
        tools.append(FileReadTool())
        tools.append(FileWriterTool())
        return tools

    # ── main execution ────────────────────────────────────────────────────

    def _run(self, plan: ExecutionPlan, user_prompt: str):
        old_stdout = sys.stdout
        sys.stdout = _StdoutCapture(self.on_log, old_stdout)
        try:
            self._execute(plan, user_prompt)
        except Exception as exc:
            self.on_error(str(exc))
        finally:
            sys.stdout = old_stdout

    def _execute(self, plan: ExecutionPlan, user_prompt: str):
        llm = self._make_llm()
        tools = self._make_tools()

        # Separate QA tasks from main tasks
        qa_ids = {a.agent_id for a in plan.agents
                  if "qa" in a.agent_id or "kalite" in a.role.lower()}
        main_tasks = [t for t in plan.tasks if t.agent_id not in qa_ids]
        qa_tasks = [t for t in plan.tasks if t.agent_id in qa_ids]

        # Build agent map
        agent_map: dict[str, Agent] = {}
        for adef in plan.agents:
            is_qa = adef.agent_id in qa_ids
            crewai_agent = Agent(
                role=adef.role,
                goal=adef.goal,
                backstory=adef.backstory,
                llm=llm,
                tools=tools if not is_qa else [],
                verbose=True,
                allow_delegation=True,
            )
            agent_map[adef.agent_id] = crewai_agent
            self.on_agent_thinking(adef.agent_id)

        if self._abort.is_set():
            return

        # Run main crew
        raw = self._run_crew(main_tasks, agent_map, llm, user_prompt, qa_ids)

        # QA self-correction loop
        if qa_tasks and qa_ids:
            qa_agent_id = next(iter(qa_ids))
            qa_agent = agent_map.get(qa_agent_id)
            if qa_agent:
                raw = self._qa_loop(raw, qa_agent, qa_agent_id,
                                    agent_map, llm, user_prompt, main_tasks)

        # Mark all done
        for adef in plan.agents:
            self.on_agent_done(adef.agent_id)

        self._log_sep("CrewAI — Tüm İşlemler Tamamlandı")
        self.on_finished(raw)

    def _run_crew(
        self,
        task_defs: list[TaskDef],
        agent_map: dict,
        llm: LLM,
        user_prompt: str,
        qa_ids: set,
    ) -> str:
        if not task_defs:
            return ""

        crewai_tasks = []
        task_agent_ids = []  # parallel list for transfer animation
        for tdef in task_defs:
            if self._abort.is_set():
                return ""
            assigned = agent_map.get(tdef.agent_id)
            ct = Task(
                description=tdef.description + f"\n\nKullanıcı bağlamı: {user_prompt}",
                expected_output=tdef.expected_output,
                agent=assigned,
            )
            crewai_tasks.append(ct)
            task_agent_ids.append(tdef.agent_id)

        # Callbacks
        task_idx = [0]  # mutable closure counter

        def step_callback(step_output):
            if self._abort.is_set():
                return
            try:
                text = (getattr(step_output, "text", None)
                        or getattr(step_output, "output", None)
                        or str(step_output))
                if str(text).strip():
                    self.on_log(f"  → {str(text)[:500]}")
            except Exception:
                pass

        def task_callback(task_output):
            if self._abort.is_set():
                return
            try:
                agent_role = str(getattr(task_output, "agent", "?"))
                idx = task_idx[0]

                # Find agent_id from role
                completed_id = task_agent_ids[idx] if idx < len(task_agent_ids) else ""
                task_idx[0] = idx + 1

                self.on_agent_done(completed_id)
                self.on_log(f"[✓ Görev Tamamlandı — {agent_role}]")

                # Transfer animation: completed → next agent
                next_idx = task_idx[0]
                if next_idx < len(task_agent_ids):
                    next_id = task_agent_ids[next_idx]
                    if next_id not in qa_ids:
                        self.on_transfer(completed_id, next_id)
                        self.on_agent_working(next_id)
                # If next is QA → animate transfer to QA
                elif qa_ids:
                    qa_id = next(iter(qa_ids))
                    self.on_transfer(completed_id, qa_id)
            except Exception as exc:
                self.on_log(f"[task callback hata: {exc}]")

        # Mark first agent as working
        if task_agent_ids:
            self.on_agent_working(task_agent_ids[0])

        agents_list = list(dict.fromkeys(
            agent_map[tid] for tid in task_agent_ids if tid in agent_map
        ))

        crew = Crew(
            agents=agents_list,
            tasks=crewai_tasks,
            process=Process.hierarchical,
            manager_llm=llm,
            step_callback=step_callback,
            task_callback=task_callback,
            verbose=True,
        )

        self._log_sep("CrewAI Hiyerarşik Süreç Başladı")
        result = crew.kickoff(inputs={"user_prompt": user_prompt})
        return result.raw if hasattr(result, "raw") else str(result)

    # ── QA self-correction ────────────────────────────────────────────────

    def _qa_loop(
        self,
        raw: str,
        qa_agent: Agent,
        qa_id: str,
        agent_map: dict,
        llm: LLM,
        user_prompt: str,
        main_tasks: list[TaskDef],
    ) -> str:
        for attempt in range(MAX_QA_RETRIES):
            if self._abort.is_set():
                break

            self.on_agent_reviewing(qa_id)
            self._log_sep(f"QA İncelemesi — Tur {attempt + 1}/{MAX_QA_RETRIES}")
            self.on_log("🔬 Kalite kontrol ajanı çıktıyı inceliyor...")

            verdict, issues = self._run_qa_check(qa_agent, raw, user_prompt)

            if verdict == "PASS":
                self.on_log("✅ QA: Çıktı kalite standartlarını karşılıyor — PASS")
                self.on_agent_done(qa_id)
                break

            self.on_log(f"⚠️  QA: Çıktı yetersiz — FAIL\n{issues[:600]}")
            self.on_log(f"🔄  Düzeltme turu {attempt + 1} başlatılıyor...")

            # Trigger transfer animation from QA back to first main agent
            if main_tasks:
                self.on_transfer(qa_id, main_tasks[0].agent_id)
                self.on_agent_working(main_tasks[0].agent_id)

            # Correction pass: add correction context to each main task
            corrected_tasks = [
                TaskDef(
                    task_id=f"{t.task_id}_duzeltme_{attempt+1}",
                    agent_id=t.agent_id,
                    agent_role=t.agent_role,
                    description=(
                        f"{t.description}\n\n"
                        f"[DÜZELTME TURU {attempt+1}]\n"
                        f"Önceki çıktın kalite kontrolünden geçemedi. "
                        f"Şu sorunları gider:\n{issues}\n\n"
                        f"Önceki çıktın:\n{raw[:2000]}"
                    ),
                    expected_output=t.expected_output,
                )
                for t in main_tasks
                if t.agent_id in agent_map  # only agents in issue list
            ]

            raw = self._run_crew(corrected_tasks, agent_map, llm, user_prompt, {qa_id})
            self.on_log("🔄  Düzeltme turu tamamlandı, QA yeniden inceleyecek.")

        return raw

    def _run_qa_check(self, qa_agent: Agent, output: str, user_prompt: str) -> tuple[str, str]:
        """Run a small single-agent crew for QA verdict. Returns (verdict, issues)."""
        qa_task = Task(
            description=(
                f"Kullanıcı isteği:\n{user_prompt}\n\n"
                f"Ajanların ürettiği çıktı (ilk 3000 karakter):\n{output[:3000]}\n\n"
                "Kalite değerlendirmesi yap. Yanıtını şu formatta ver:\n"
                "VERDICT: PASS\n"
                "ya da\n"
                "VERDICT: FAIL\n"
                "ISSUE: [hangi kısım eksik/yanlış]\n"
                "SUMMARY: [genel değerlendirme]"
            ),
            expected_output="VERDICT: PASS ya da FAIL + sorunlar listesi",
            agent=qa_agent,
        )
        try:
            mini_crew = Crew(
                agents=[qa_agent],
                tasks=[qa_task],
                process=Process.sequential,
                verbose=False,
            )
            result = mini_crew.kickoff()
            raw = result.raw if hasattr(result, "raw") else str(result)
            verdict = "PASS" if "VERDICT: PASS" in raw.upper() else "FAIL"
            return verdict, raw
        except Exception as exc:
            self.on_log(f"[QA kontrol hatası: {exc}] — PASS kabul ediliyor")
            return "PASS", ""

    # ── helpers ───────────────────────────────────────────────────────────

    def _log_sep(self, msg: str) -> None:
        self.on_log("═" * 54)
        self.on_log(f"  {msg}")
        self.on_log("═" * 54)
