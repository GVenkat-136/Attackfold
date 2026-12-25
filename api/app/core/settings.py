from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV = Path(__file__).resolve().parents[3] / ".env"


class ApiSettings(BaseSettings):
    """Only the variables the API uses. Everything else in .env is ignored."""

    model_config = SettingsConfigDict(
        env_file=ROOT_ENV,
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_base_url: str = "http://localhost:4700"
    session_secret: SecretStr | None = None
    google_client_id: str | None = None
    google_client_secret: SecretStr | None = None
    # The GitHub App. Its private key belongs to the workers only.
    github_app_slug: str | None = None
    github_client_id: str | None = None
    github_client_secret: SecretStr | None = None
    token_encryption_key: SecretStr | None = None
    database_url: SecretStr | None = None
    redis_url: SecretStr = SecretStr("redis://127.0.0.1:4703/0")


@lru_cache
def get_settings() -> ApiSettings:
    return ApiSettings()
