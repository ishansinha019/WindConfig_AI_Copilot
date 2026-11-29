from __future__ import annotations

from typing import Protocol

import httpx

from app.core.config import settings


class AIUnavailableError(RuntimeError):
    """Raised when the local Ollama LLM service is unreachable or fails."""


class LLMClient(Protocol):
    model: str

    def is_available(self) -> tuple[bool, str | None]:
        ...

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        ...


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model
        self.timeout_seconds = timeout_seconds or settings.ollama_timeout_seconds

    def is_available(self) -> tuple[bool, str | None]:
        try:
            with httpx.Client(timeout=1.5) as client:
                response = client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
            return True, None
        except httpx.HTTPError as exc:
            return False, f"Local AI (Ollama) unavailable at {self.base_url}: {exc}"

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(f"{self.base_url}/api/chat", json=payload)
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AIUnavailableError(
                f"Local AI (Ollama) timed out after {self.timeout_seconds}s at {self.base_url}."
            ) from exc
        except httpx.HTTPError as exc:
            raise AIUnavailableError(
                f"Local AI (Ollama) is not reachable at {self.base_url}. "
                "Core contract workflows continue to work normally."
            ) from exc

        data = response.json()
        message = data.get("message") or {}
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise AIUnavailableError("Local AI (Ollama) returned an empty response.")
        return content.strip()


def get_llm_client() -> LLMClient:
    return OllamaClient()
