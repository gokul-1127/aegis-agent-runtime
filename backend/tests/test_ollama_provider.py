"""Tests for the Ollama provider using an in-memory HTTP transport."""
from __future__ import annotations

import httpx
import pytest

from app.config import Settings
from app.providers.factory import create_provider
from app.providers.ollama import OllamaProvider
from app.providers.provider import ProviderExecutionError, ProviderTimeoutError


def test_ollama_provider_success():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/generate"
        body = __import__("json").loads(request.content)
        assert body["model"] == "test-model"
        assert body["prompt"] == "Say hello"
        assert body["stream"] is False
        return httpx.Response(
            200,
            json={"response": "Hello from Ollama", "done": True},
        )

    provider = OllamaProvider(
        model="test-model",
        transport=httpx.MockTransport(handler),
    )
    result = provider.execute({"prompt": "Say hello"})

    assert result.success is True
    assert result.output == {
        "provider": "ollama",
        "model": "test-model",
        "response": "Hello from Ollama",
        "done": True,
    }
    assert result.duration_ms >= 0


def test_ollama_provider_builds_prompt_from_json_input():
    provider = OllamaProvider(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, json={"response": "Completed", "done": True}
            )
        )
    )
    result = provider.execute({"operation": "summarize", "count": 2})

    assert result.success is True
    assert result.output["response"] == "Completed"


def test_ollama_provider_http_error():
    provider = OllamaProvider(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(503, text="unavailable")
        )
    )

    with pytest.raises(ProviderExecutionError, match="HTTP 503"):
        provider.execute({"prompt": "hello"})


def test_ollama_provider_invalid_response():
    provider = OllamaProvider(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, json={"unexpected": "value"})
        )
    )

    with pytest.raises(ProviderExecutionError, match="did not contain"):
        provider.execute({"prompt": "hello"})


def test_ollama_provider_timeout():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    provider = OllamaProvider(transport=httpx.MockTransport(handler))

    with pytest.raises(ProviderTimeoutError, match="timed out"):
        provider.execute({"prompt": "hello"})


def test_provider_factory_selects_ollama():
    config = Settings(
        llm_provider="ollama",
        ollama_model="test-model",
        ollama_base_url="http://localhost:11434",
    )

    provider = create_provider(config)

    assert isinstance(provider, OllamaProvider)
    assert provider.model == "test-model"


def test_provider_factory_rejects_unknown_provider():
    config = Settings(llm_provider="unknown")

    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        create_provider(config)


def test_provider_factory_respects_disabled_mock_provider():
    config = Settings(llm_provider="mock", mock_provider_enabled=False)

    with pytest.raises(ValueError, match="Mock provider is disabled"):
        create_provider(config)
