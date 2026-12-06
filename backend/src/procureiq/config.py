from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PROCUREIQ_", env_file=".env")
    database_url: str = "sqlite:///./data/procureiq.db"
    storage_root: Path = Path("data/documents")
