from functools import lru_cache
from typing import Any

from authlib.integrations.starlette_client import OAuth, StarletteOAuth2App

from app.core.settings import ApiSettings, get_settings

METADATA_URL = "https://accounts.google.com/.well-known/openid-configuration"


def build_google_client(settings: ApiSettings, **client_options: Any) -> StarletteOAuth2App | None:
    """Returns None when the Google credentials are missing from .env."""
    if not settings.google_client_id or not settings.google_client_secret:
        return None
    oauth = OAuth()
    oauth.register(
        "google",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret.get_secret_value(),
        server_metadata_url=METADATA_URL,
        client_kwargs={
            "scope": "openid email profile",
            "code_challenge_method": "S256",
            "timeout": 10,
            **client_options,
        },
    )
    client: StarletteOAuth2App = oauth.create_client("google")
    return client


@lru_cache
def get_google_client() -> StarletteOAuth2App | None:
    return build_google_client(get_settings())
