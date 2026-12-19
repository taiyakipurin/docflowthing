from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        env_prefix="",
        extra="ignore",
    )

    database_url: str
    secret_key: str = Field(min_length=32)

    redis_url: str
    refresh_token_ttl: int = 60* 60 * 24 * 7

    celery_broker_url: str
    celery_result_backend: str

settings = Settings()