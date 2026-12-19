"""Provider construction based on application settings."""
from __future__ import annotations

from app.config import Settings, settings
from app.providers.mock import MockProvider
from app.providers.ollama import OllamaProvider
from app.providers.provider import BaseProvider


def create_provider(config: Settings = settings) -> BaseProvider:
    """Create the configured provider, failing clearly on unknown providers."""
    provider_name = config.llm_provider.strip().lower()

    if provider_name == "mock":
        if not config.mock_provider_enabled:
            raise ValueError(
                "Mock provider is disabled; configure llm_provider=ollama "
                "or explicitly enable the mock provider."
            )
        return MockProvider()

    if provider_name == "ollama":
        return OllamaProvider(
            base_url=config.ollama_base_url,
            model=config.ollama_model,
            timeout_seconds=config.ollama_timeout_seconds,
        )

    raise ValueError(
        f"Unsupported LLM provider: {config.llm_provider!r}. "
        "Supported providers: mock, ollama."
    )
