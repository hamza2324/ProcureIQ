from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PROCUREIQ_", env_file=".env")
    database_url: str = "sqlite:///./data/procureiq.db"
    storage_root: Path = Path("data/documents")
    desktop_mode: bool = True
    desktop_trusted_clients: list[str] = ["127.0.0.1", "::1", "testclient"]
    ocr_enabled: bool = True
    live_ai_enabled: bool = False
    provider_url: str = "http://127.0.0.1:11434/v1"
    provider_model: str = "qwen2.5:1.5b"
    provider_api_key: str | None = None
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
