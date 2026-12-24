import logging
from typing import Annotated

import httpx2
from authlib.integrations.starlette_client import OAuthError, StarletteOAuth2App
from fastapi import APIRouter, Depends, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse
from starlette.responses import Response as StarletteResponse

from app.auth.cookies import (
    clear_session_cookie,
    session_cookie_name,
    set_session_cookie,
)
from app.auth.dependencies import CurrentUser, Database, Settings, require_same_origin
from app.auth.google import get_google_client
from app.core.logging import CALLBACK_PATH
from app.core.settings import ApiSettings
from app.schemas.auth import MeResponse
from app.services.accounts import EmailInUse, sign_in_google
from app.services.me import describe_user
from app.services.sessions import end_all_sessions, end_session, start_session

router = APIRouter(prefix="/api/v1/auth")
logger = logging.getLogger(__name__)

Google = Annotated[StarletteOAuth2App | None, Depends(get_google_client)]


def back_to_app(settings: ApiSettings, error: str | None = None) -> RedirectResponse:
    """Always redirects to our own web app, so there is no open redirect."""
    query = f"?auth_error={error}" if error else ""
    return RedirectResponse(f"{settings.app_base_url.rstrip('/')}/{query}", status_code=303)


@router.get("/google/login")
async def google_login(request: Request, settings: Settings, google: Google) -> StarletteResponse:
    if google is None:
        logger.warning("Google sign-in is not configured")
        return back_to_app(settings, "provider_failed")
    # Built from our own setting, never from the request's Host header.
    redirect_uri = f"{settings.app_base_url.rstrip('/')}{CALLBACK_PATH}"
    try:
        response: StarletteResponse = await google.authorize_redirect(request, redirect_uri)
    except (OAuthError, httpx2.HTTPError) as error:
        logger.warning("Google sign-in could not start: %s", type(error).__name__)
        return back_to_app(settings, "provider_failed")
    return response


@router.get("/google/callback")
async def google_callback(
    request: Request, db: Database, settings: Settings, google: Google
) -> RedirectResponse:
    if google is None:
        return back_to_app(settings, "provider_failed")
    try:
        token = await google.authorize_access_token(request)
    except (OAuthError, httpx2.HTTPError) as error:
        # Only the type: the message can carry values from the request.
        logger.warning("Google sign-in failed: %s", type(error).__name__)
        return back_to_app(settings, "provider_failed")
    finally:
        request.session.clear()

    claims = token.get("userinfo")
    if not claims or not claims.get("sub") or not claims.get("email"):
        return back_to_app(settings, "provider_failed")
    if claims.get("email_verified") not in (True, "true"):
        return back_to_app(settings, "unverified_email")

    try:
        user = await run_in_threadpool(
            sign_in_google,
            db,
            claims["sub"],
            claims["email"],
            claims.get("name", ""),
            claims.get("picture"),
        )
    except EmailInUse:
        return back_to_app(settings, "provider_failed")

    # A fresh token at every sign-in; any earlier one in this browser is ended.
    previous = request.cookies.get(session_cookie_name(settings))
    if previous:
        await run_in_threadpool(end_session, db, settings, previous)
    session_token = await run_in_threadpool(start_session, db, settings, user.id)
    response = back_to_app(settings)
    set_session_cookie(response, settings, session_token)
    return response


@router.get("/me")
def me(user: CurrentUser, db: Database, response: Response) -> MeResponse:
    response.headers["Cache-Control"] = "no-store"
    return describe_user(db, user)


@router.post("/logout", status_code=204, dependencies=[Depends(require_same_origin)])
def logout(request: Request, response: Response, db: Database, settings: Settings) -> None:
    token = request.cookies.get(session_cookie_name(settings))
    if token:
        end_session(db, settings, token)
    clear_session_cookie(response, settings)


@router.post("/logout-all", status_code=204, dependencies=[Depends(require_same_origin)])
def logout_all(user: CurrentUser, response: Response, db: Database, settings: Settings) -> None:
    end_all_sessions(db, user.id)
    clear_session_cookie(response, settings)
