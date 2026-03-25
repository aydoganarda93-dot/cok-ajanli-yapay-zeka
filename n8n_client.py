"""n8n API client for the SaaS Factory integration.

Communicates with the local n8n instance to:
- Trigger the Manual SaaS Generator workflow
- Query execution history
- Read the factory_log.json for the project registry
"""
import json
import os
import threading
from pathlib import Path
from typing import Callable, Optional

try:
    import urllib.request as urllib_req
    import urllib.error as urllib_err
except ImportError:
    pass

N8N_BASE = os.environ.get("N8N_BASE_URL", "http://localhost:5678")
N8N_API_KEY = os.environ.get("N8N_API_KEY", "")  # Set in .env: N8N_API_KEY=your-token

FACTORY_LOG = Path(os.environ.get(
    "SAAS_FACTORY_LOG",
    str(Path.home() / "saas_factory" / "factory_log.json"),
))
MANUAL_WEBHOOK_URL = f"{N8N_BASE}/webhook/saas-generate"
DAILY_WORKFLOW_ID = os.environ.get("N8N_DAILY_WORKFLOW_ID", "")
MANUAL_WORKFLOW_ID = os.environ.get("N8N_MANUAL_WORKFLOW_ID", "")


def _api_request(method: str, path: str, body: Optional[dict] = None) -> dict:
    url = f"{N8N_BASE}/api/v1{path}"
    data = json.dumps(body).encode() if body else None
    req = urllib_req.Request(
        url, data=data, method=method,
        headers={
            "X-N8N-API-KEY": N8N_API_KEY,
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib_req.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib_err.HTTPError as e:
        return {"error": e.read().decode(), "status": e.code}
    except Exception as e:
        return {"error": str(e)}


def is_n8n_running() -> bool:
    try:
        req = urllib_req.Request(
            f"{N8N_BASE}/api/v1/workflows",
            headers={"X-N8N-API-KEY": N8N_API_KEY},
        )
        with urllib_req.urlopen(req, timeout=3):
            return True
    except Exception:
        return False


def get_workflows() -> list:
    data = _api_request("GET", "/workflows")
    return data.get("data", [])


def get_executions(workflow_id: str, limit: int = 10) -> list:
    data = _api_request("GET", f"/executions?workflowId={workflow_id}&limit={limit}")
    return data.get("data", [])


def trigger_manual_generation(
    topic: str = "",
    anthropic_key: str = "",
    on_result: Optional[Callable[[dict], None]] = None,
    on_error: Optional[Callable[[str], None]] = None,
) -> None:
    """Trigger the Manual SaaS Generator workflow via webhook (runs in thread)."""

    def _run():
        payload = {}
        if topic:
            payload["topic"] = topic
        if anthropic_key:
            payload["anthropic_key"] = anthropic_key

        data = json.dumps(payload).encode()
        req = urllib_req.Request(
            MANUAL_WEBHOOK_URL, data=data, method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib_req.urlopen(req, timeout=300) as resp:
                result = json.loads(resp.read().decode())
                if on_result:
                    on_result(result)
        except Exception as e:
            if on_error:
                on_error(str(e))

    threading.Thread(target=_run, daemon=True).start()


def load_factory_log() -> list:
    """Return the list of generated SaaS projects from factory_log.json."""
    try:
        with open(FACTORY_LOG, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except Exception:
        return []


def open_project_folder(project_dir: str) -> None:
    """Open the project directory in Windows Explorer."""
    import subprocess
    try:
        subprocess.Popen(["explorer", project_dir])
    except Exception:
        pass
