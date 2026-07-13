from typing import Optional
import json
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config.json"


def load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {}


def _ai_config() -> dict:
    return load_config().get("ai", {})


def _routes() -> dict:
    return load_config().get("model_routes", {})


def model_for(role: Optional[str] = None) -> str:
    ai = _ai_config()
    routes = _routes()
    role = (role or "fallback").lower()
    return routes.get(role) or routes.get("fallback") or ai.get("default_model", "qwen2.5-coder:7b")


def base_url() -> str:
    return _ai_config().get("base_url", "http://localhost:11434").rstrip("/")


def timeout_seconds() -> int:
    return int(_ai_config().get("timeout_seconds", 300))


def list_models() -> list[str]:
    req = urllib.request.Request(base_url() + "/api/tags", method="GET")
    with urllib.request.urlopen(req, timeout=timeout_seconds()) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [m.get("name", "") for m in data.get("models", []) if m.get("name")]


def _print_progress(message: str) -> None:
    print(message, flush=True)


def ask_ollama(prompt: str, role: str = "fallback", model: Optional[str] = None, system: Optional[str] = None) -> str:
    """Ask Ollama with visible progress.

    Uses streaming mode by default so long local generations don't look frozen.
    Works on Python 3.9+.
    """
    chosen = model or model_for(role)
    ai = _ai_config()
    stream = bool(ai.get("stream", True))
    payload = {
        "model": chosen,
        "prompt": prompt,
        "stream": stream,
        "options": {"temperature": float(ai.get("temperature", 0.25))},
    }
    if system:
        payload["system"] = system

    _print_progress(f"[Ollama] role={role} model={chosen} prompt_chars={len(prompt)} stream={stream}")
    _print_progress("[Ollama] sending request... if this pauses, the local model is loading/thinking.")

    req = urllib.request.Request(
        base_url() + "/api/generate",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout_seconds()) as resp:
            if not stream:
                data = json.loads(resp.read().decode("utf-8"))
                text = data.get("response", "").strip()
                _print_progress(f"[Ollama] done in {time.time() - started:.1f}s response_chars={len(text)}")
                return text

            chunks = []
            token_chars = 0
            last_notice = time.time()
            for raw_line in resp:
                if not raw_line:
                    continue
                try:
                    data = json.loads(raw_line.decode("utf-8"))
                except Exception:
                    continue
                part = data.get("response", "")
                if part:
                    chunks.append(part)
                    token_chars += len(part)
                    # Show small live progress without dumping the whole generated script to console.
                    now = time.time()
                    if token_chars % 500 < len(part) or now - last_notice > 5:
                        sys.stdout.write(".")
                        sys.stdout.flush()
                        last_notice = now
                if data.get("done"):
                    break
            text = "".join(chunks).strip()
            sys.stdout.write("\n")
            sys.stdout.flush()
            _print_progress(f"[Ollama] done in {time.time() - started:.1f}s response_chars={len(text)}")
            return text
    except urllib.error.URLError as e:
        raise RuntimeError(f"Ollama connection failed. Is Ollama running? Details: {e}") from e
