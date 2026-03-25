"""Configuration: reads from .env file first, falls back to config.json."""
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).parent
else:
    BASE_DIR = Path(__file__).parent

# Load .env from project directory
_env_path = BASE_DIR / ".env"
load_dotenv(_env_path)

CONFIG_PATH = BASE_DIR / "config.json"

DEFAULTS = {
    "api_key": "",
    "model": "anthropic/claude-sonnet-4-6",
    "max_tokens": 8192,
    "serper_key": "",
}


def load() -> dict:
    """Load config, .env values take priority over config.json."""
    saved = {}
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
        except Exception:
            pass

    cfg = {**DEFAULTS, **saved}

    # Environment variables override everything
    if os.environ.get("ANTHROPIC_API_KEY"):
        cfg["api_key"] = os.environ["ANTHROPIC_API_KEY"]
    if os.environ.get("MODEL"):
        cfg["model"] = os.environ["MODEL"]
    if os.environ.get("SERPER_API_KEY"):
        cfg["serper_key"] = os.environ["SERPER_API_KEY"]
    if os.environ.get("MAX_TOKENS"):
        try:
            cfg["max_tokens"] = int(os.environ["MAX_TOKENS"])
        except ValueError:
            pass

    # Ensure model has anthropic prefix for litellm
    model = cfg["model"]
    if "claude" in model and not model.startswith("anthropic/"):
        cfg["model"] = f"anthropic/{model}"

    return cfg


def save(data: dict) -> None:
    merged = {**load(), **data}
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=2, ensure_ascii=False)


def get_api_key() -> str:
    key = load().get("api_key", "").strip()
    if not key:
        raise ValueError("API anahtarı bulunamadı. Lütfen .env dosyasına veya Ayarlar'a girin.")
    return key
