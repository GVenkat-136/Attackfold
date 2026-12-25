from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[1] / ".env"


class WorkerSettings(BaseSettings):
    """Only the variables the workers use. Everything else in .env is ignored."""

    model_config = SettingsConfigDict(
        env_file=ROOT_ENV,
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,
    )

    database_url: SecretStr | None = None
    github_app_id: str | None = None
    github_app_private_key_file: str | None = None
    redis_url: SecretStr = SecretStr("redis://127.0.0.1:4703/0")


@lru_cache
def get_settings() -> WorkerSettings:
    return WorkerSettings()
