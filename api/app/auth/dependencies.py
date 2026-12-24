from typing import Annotated
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.auth.cookies import session_cookie_name
from app.core.database import get_db
from app.core.settings import ApiSettings, get_settings
from app.models import User
from app.services.sessions import find_user

Database = Annotated[Session, Depends(get_db)]
Settings = Annotated[ApiSettings, Depends(get_settings)]


def current_user(request: Request, db: Database, settings: Settings) -> User:
    token = request.cookies.get(session_cookie_name(settings))
    user = find_user(db, settings, token) if token else None
    if user is None:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def require_same_origin(request: Request, settings: Settings) -> None:
    """Refuses state-changing requests sent from another site."""
    base = urlsplit(settings.app_base_url)
    if request.headers.get("origin") != f"{base.scheme}://{base.netloc}":
        raise HTTPException(status_code=403, detail="This request came from another site.")
