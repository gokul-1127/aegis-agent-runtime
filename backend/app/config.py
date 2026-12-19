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

    # Set a unique value through the environment before exposing the API publicly.
    secret_key: str = ""
    api_key: str = ""
    access_token_expire_minutes: int = 60

    llm_provider: str = "mock"
    mock_provider_enabled: bool = True
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2"
    ollama_timeout_seconds: float = 120.0


settings = Settings()
