from __future__ import annotations

from typing import Protocol

import httpx

from app.core.config import settings

_GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


class AIUnavailableError(RuntimeError):
    """Raised when the Gemini AI service is unconfigured, unreachable, or fails."""


class AIRateLimitError(RuntimeError):
    """Raised when the upstream Gemini API rate limit (HTTP 429) is exceeded."""


class LLMClient(Protocol):
    model: str

    def is_available(self) -> tuple[bool, str | None]:
        ...

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        ...


class GeminiClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float | None = None,
        max_output_tokens: int | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else settings.gemini_api_key) or ""
        self.model = model or settings.gemini_model
        self.timeout_seconds = timeout_seconds or settings.gemini_timeout_seconds
        self.max_output_tokens = max_output_tokens or settings.gemini_max_output_tokens

    def is_available(self) -> tuple[bool, str | None]:
        if not self.api_key.strip():
            return False, "GEMINI_API_KEY is not configured."
        return True, None

    def chat(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key.strip():
            raise AIUnavailableError(
                "GEMINI_API_KEY is not configured. Core contract workflows continue to work normally."
            )

        url = f"{_GEMINI_API_BASE}/{self.model}:generateContent"
        payload = {
            "systemInstruction": {
                "parts": [{"text": system_prompt}],
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_prompt}],
                }
            ],
            "generationConfig": {
                "maxOutputTokens": self.max_output_tokens,
                "temperature": 0.2,
            },
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key.strip(),
        }

        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AIUnavailableError(
                f"Gemini API timed out after {self.timeout_seconds}s."
            ) from exc
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 429:
                raise AIRateLimitError(
                    "Gemini API rate limit reached. Please wait a few seconds and try again."
                ) from exc
            raise AIUnavailableError(
                f"Gemini API request failed with HTTP {exc.response.status_code}."
            ) from exc
        except httpx.HTTPError as exc:
            raise AIUnavailableError(
                "Gemini API is currently unreachable. Core contract workflows continue to work normally."
            ) from exc

        data = response.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise AIUnavailableError("Gemini API returned no response candidates.")

        parts = (candidates[0].get("content") or {}).get("parts") or []
        text_chunks = [
            part.get("text", "")
            for part in parts
            if isinstance(part, dict) and not part.get("thought")
        ]
        content = "".join(text_chunks).strip()
        if not content:
            raise AIUnavailableError("Gemini API returned an empty response.")
        return content


def get_llm_client() -> LLMClient:
    return GeminiClient()
