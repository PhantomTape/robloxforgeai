from typing import Optional
from core.ollama_client import ask_ollama, model_for, list_models

class AIProvider:
    def complete(self, role: str, prompt: str, system: Optional[str] = None) -> str:
        try:
            return ask_ollama(prompt=prompt, role=role, system=system)
        except Exception as exc:
            return f"[LOCAL FALLBACK - Ollama unavailable for role={role}]\nReason: {exc}\n\nPrompt was:\n{prompt[:3000]}"

    def status(self) -> tuple[list[str], str]:
        return list_models(), model_for('fallback')
