<div align="center">

# 🤖 Çok Ajanlı Yapay Zeka

**Multi-Agent AI Desktop App powered by CrewAI & Claude**

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)](https://python.org)
[![CrewAI](https://img.shields.io/badge/CrewAI-1.11.0-orange)](https://crewai.com)
[![Anthropic](https://img.shields.io/badge/Claude-Sonnet_4.6-blueviolet?logo=anthropic)](https://anthropic.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

*Write one prompt. Watch AI agents collaborate in real time.*

![Demo Screenshot](assets/demo.gif)

</div>

---

## ✨ What It Does

You write a single prompt in Turkish or English. The app:

1. **Plans** — An orchestrator calls Claude to generate a dynamic team of AI agents and tasks tailored to your prompt
2. **Previews** — Shows the full execution plan before running; you can add, remove, or reorder tasks
3. **Executes** — A CrewAI hierarchical crew runs the plan; each agent works on its assigned task
4. **QA Loop** — A Quality Assurance agent reviews the output and triggers correction passes if needed
5. **Delivers** — Final report rendered in markdown; extracted code files available for download as ZIP

---

## 🖥️ Interface

```
┌─────────────────────────────────────────────────────────────┐
│  🤖 Çok Ajanlı Yapay Zeka · CrewAI   ● Status  [🏭][👥][⚙]  │
├──────────────┬──────────────────────────────────────────────┤
│              │  🏢 Live Agent Office (animated canvas)       │
│   PROMPT     │  ┌────┐ ~~~→ ┌─────┐ ~~~→ ┌────┐            │
│   PANEL      │  │ QA │      │ Dev │       │ Mkt│            │
│              ├──────────────────────────────────────────────┤
│              │  🖥 Terminal Log (real-time, color-coded)     │
├──────────────┴──────────────────────────────────────────────┤
│  📋 Final Report (markdown)     │  📁 File Tree + ZIP       │
└─────────────────────────────────────────────────────────────┘
```

- **Live Agent Office** — animated cards show each agent's state (Thinking → Working → Reviewing → Done)
- **Transfer animations** — cyan particles flow between agents as tasks hand off
- **Hacker-style terminal** — timestamped, color-coded CrewAI logs stream in real time
- **File tree** — automatically extracts code blocks from the output; export as ZIP

---

## 🏭 SaaS Factory (n8n Integration)

Built-in automation that generates **one deployable micro-SaaS per day**:

| Workflow | Trigger |
|---|---|
| 🏭 Daily Micro-SaaS Factory | Every day at 10:00 AM (cron) |
| 🚀 Manual SaaS Generator | POST `/webhook/saas-generate` |

Each run produces: `index.html`, `app.js`, `server.py`, `requirements.txt`, `README.md`, `BUSINESS_PLAN.md`

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
```

```env
ANTHROPIC_API_KEY=sk-ant-...
MODEL=anthropic/claude-sonnet-4-6   # optional
SERPER_API_KEY=...                  # optional — enables web search
```

### 3. Run

```bash
python main.py
```

---

## 📦 Build as .exe

```bash
build.bat
# → dist/CokAjanliYapayZeka.exe
```

Single-file Windows executable; no Python installation required for end users.

---

## 🔧 Tech Stack

| Layer | Technology |
|---|---|
| GUI | `customtkinter` 5.x + `tkinter.Canvas` |
| AI Orchestration | `crewai` 1.11.0 — `Process.hierarchical` |
| AI Tools | `crewai_tools` (SerperDevTool, FileReadTool, FileWriterTool) |
| LLM | Anthropic Claude via LiteLLM (`anthropic/claude-sonnet-4-6`) |
| Planning | Anthropic SDK 0.86.0 (direct, pre-CrewAI phase) |
| Automation | n8n 2.9.2 (SaaS Factory workflows) |
| Config | `python-dotenv` + `config.json` |
| Resilience | `backoff` (exponential retry) + `json_repair` |
| Packaging | PyInstaller `--onefile --windowed` |

---

## 📁 Project Structure

```
multi_agent_ai/
│
├── main.py              # Entry point — SSL fix + launch
├── config.py            # Config loader (.env > config.json > defaults)
├── models.py            # AgentDef, TaskDef, ExecutionPlan dataclasses
├── planner.py           # Phase 1: Anthropic SDK → JSON execution plan
├── crew_builder.py      # Phase 2+3: CrewAI crew + QA self-correction loop
├── agents_config.py     # Custom agent library (agents.json)
├── n8n_client.py        # n8n API + webhook client
│
├── ui/
│   ├── app_window.py    # Main window — 3-zone SaaS layout
│   ├── office_canvas.py # Live agent office (Canvas, animations)
│   ├── terminal_log.py  # Hacker-style log (timestamp + color tags)
│   ├── file_tree.py     # Code extraction + ZIP export
│   ├── synthesis_panel.py  # Final report + file tree
│   ├── prompt_panel.py  # Prompt input + Run/Stop
│   ├── plan_preview.py  # Plan approval modal
│   ├── agents_manager.py   # Agent library management
│   ├── settings_panel.py   # API key + model settings
│   └── n8n_panel.py     # SaaS Factory control panel
│
├── .env.example         # Config template
├── requirements.txt
├── build.bat            # PyInstaller → .exe
└── baslat_n8n.bat       # Start n8n for SaaS Factory
```

---

## 🤖 Agent States

| State | Color | Meaning |
|---|---|---|
| `IDLE` | Gray | Waiting |
| `THINKING` | Blue | Planning / reasoning |
| `WORKING` | Orange | Executing task |
| `REVIEWING` | Purple | QA checking output |
| `DONE` | Green | Task complete |
| `ERROR` | Red | Failed |

---

## ⚙️ n8n SaaS Factory Setup

```bash
# 1. Start n8n
baslat_n8n.bat

# 2. Add to .env
N8N_API_KEY=your-n8n-api-key
N8N_BASE_URL=http://localhost:5678
N8N_DAILY_WORKFLOW_ID=your-workflow-id
N8N_MANUAL_WORKFLOW_ID=your-workflow-id

# 3. Import workflows from n8n UI
#    http://localhost:5678
```

---

## 📄 License

MIT — use freely, attribution appreciated.

---

<div align="center">
Built with ❤️ using Claude, CrewAI, and customtkinter
</div>
