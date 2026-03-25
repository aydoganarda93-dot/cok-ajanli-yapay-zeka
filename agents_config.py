"""Agent library — persistent custom agent templates stored in agents.json."""
import json
import re
import sys
import uuid
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).parent

AGENTS_PATH = BASE_DIR / "agents.json"


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9_]", "_", name.strip().lower())


def load_agents() -> list:
    if AGENTS_PATH.exists():
        try:
            with open(AGENTS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return data
        except Exception:
            pass
    return []


def save_agents(agents: list) -> None:
    with open(AGENTS_PATH, "w", encoding="utf-8") as f:
        json.dump(agents, f, indent=2, ensure_ascii=False)


def make_agent(name: str, goal: str, backstory: str) -> dict:
    slug = _slug(name)
    agent_id = slug if slug else f"agent_{uuid.uuid4().hex[:6]}"
    return {
        "id": agent_id,
        "name": name,
        "goal": goal,
        "backstory": backstory,
        "role_description": goal,   # kept for display compatibility
        "enabled": True,
    }


def enabled_agents() -> list:
    """Return only agents where enabled == True."""
    return [a for a in load_agents() if a.get("enabled", True)]
