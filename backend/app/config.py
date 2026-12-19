"""Application configuration loaded from environment variables."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AEGIS"
    app_version: str = "0.2.0"
    debug: bool = False
    database_url: str = "sqlite:///./aegis.db"
    api_v1_prefix: str = "/api/v1"
    secret_key: str = ""
    api_key: str = ""
    access_token_expire_minutes: int = 60
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    llm_provider: str = "mock"
    mock_provider_enabled: bool = True
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    ollama_timeout_seconds: float = 120.0
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60


settings = Settings()
