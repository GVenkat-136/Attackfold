from fastapi import Response

from app.core.settings import ApiSettings
from app.services.sessions import ABSOLUTE_LIFETIME


def is_https(settings: ApiSettings) -> bool:
    return settings.app_base_url.startswith("https://")


def session_cookie_name(settings: ApiSettings) -> str:
    # The __Host- prefix is only allowed on Secure cookies.
    return "__Host-attackfold_session" if is_https(settings) else "attackfold_session"


def set_session_cookie(response: Response, settings: ApiSettings, token: str) -> None:
    response.set_cookie(
        session_cookie_name(settings),
        token,
        max_age=int(ABSOLUTE_LIFETIME.total_seconds()),
        path="/",
        secure=is_https(settings),
        httponly=True,
        samesite="lax",
    )


def clear_session_cookie(response: Response, settings: ApiSettings) -> None:
    response.delete_cookie(
        session_cookie_name(settings),
        path="/",
        secure=is_https(settings),
        httponly=True,
        samesite="lax",
    )
