"""Ollama-backed provider using the local Ollama HTTP API."""
from __future__ import annotations

import json
import time
from typing import Any, Optional

import httpx

from app.providers.provider import (
    BaseProvider,
    ProviderExecutionError,
    ProviderResult,
    ProviderTimeoutError,
)


class OllamaProvider(BaseProvider):
    """Execute task prompts with a model served by Ollama."""

    name = "ollama"

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:11434",
        model: str = "llama3.2",
        timeout_seconds: float = 120.0,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        if not base_url.strip():
            raise ValueError("Ollama base_url must not be empty")
        if not model.strip():
            raise ValueError("Ollama model must not be empty")
        if timeout_seconds <= 0:
            raise ValueError("Ollama timeout_seconds must be positive")

        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._transport = transport

    def _build_prompt(self, task_input: dict[str, Any]) -> str:
        prompt = task_input.get("prompt")
        if isinstance(prompt, str) and prompt.strip():
            return prompt.strip()
        return (
            "Complete the following task using the supplied JSON input. "
            "Return a clear, useful response.\n\n"
            + json.dumps(task_input, ensure_ascii=False, sort_keys=True)
        )

    def execute(self, task_input: dict[str, Any]) -> ProviderResult:
        """Call Ollama's non-streaming /api/generate endpoint."""
        started = time.monotonic()
        payload = {
            "model": self.model,
            "prompt": self._build_prompt(task_input),
            "stream": False,
        }

        try:
            with httpx.Client(
                base_url=self.base_url,
                timeout=self.timeout_seconds,
                transport=self._transport,
            ) as client:
                response = client.post("/api/generate", json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.TimeoutException as exc:
            raise ProviderTimeoutError("Ollama request timed out") from exc
        except httpx.HTTPStatusError as exc:
            raise ProviderExecutionError(
                f"Ollama returned HTTP {exc.response.status_code}"
            ) from exc
        except httpx.RequestError as exc:
            raise ProviderExecutionError(
                f"Could not connect to Ollama: {exc}"
            ) from exc
        except (ValueError, TypeError) as exc:
            raise ProviderExecutionError(
                "Ollama returned an invalid JSON response"
            ) from exc

        generated_text = data.get("response")
        if not isinstance(generated_text, str):
            raise ProviderExecutionError(
                "Ollama response did not contain generated text"
            )

        duration_ms = (time.monotonic() - started) * 1000.0
        return ProviderResult(
            success=True,
            output={
                "provider": self.name,
                "model": self.model,
                "response": generated_text,
                "done": bool(data.get("done", False)),
            },
            duration_ms=duration_ms,
        )

    def health(self) -> bool:
        """Check whether the Ollama server is reachable."""
        try:
            with httpx.Client(
                base_url=self.base_url,
                timeout=min(self.timeout_seconds, 5.0),
                transport=self._transport,
            ) as client:
                response = client.get("/api/tags")
                response.raise_for_status()
            return True
        except httpx.HTTPError:
            return False
