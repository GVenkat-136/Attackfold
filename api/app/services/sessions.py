import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.settings import ApiSettings
from app.models import LoginSession, User

IDLE_TIMEOUT = timedelta(hours=24)
ABSOLUTE_LIFETIME = timedelta(days=30)
TOUCH_EVERY = timedelta(minutes=1)


def hash_token(settings: ApiSettings, token: str) -> str:
    if settings.session_secret is None:
        raise RuntimeError("SESSION_SECRET is not set in .env")
    key = settings.session_secret.get_secret_value().encode()
    return hmac.new(key, token.encode(), hashlib.sha256).hexdigest()


def start_session(db: Session, settings: ApiSettings, user_id: uuid.UUID) -> str:
    """Creates a session and returns the token for the cookie."""
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    db.add(
        LoginSession(
            user_id=user_id,
            token_hash=hash_token(settings, token),
            last_seen_at=now,
            expires_at=now + ABSOLUTE_LIFETIME,
        )
    )
    db.commit()
    return token


def find_user(db: Session, settings: ApiSettings, token: str) -> User | None:
    now = datetime.now(UTC)
    session = db.scalar(
        select(LoginSession).where(
            LoginSession.token_hash == hash_token(settings, token),
            LoginSession.revoked_at.is_(None),
            LoginSession.expires_at > now,
            LoginSession.last_seen_at > now - IDLE_TIMEOUT,
        )
    )
    if session is None:
        return None
    if now - session.last_seen_at > TOUCH_EVERY:
        session.last_seen_at = now
        db.commit()
    return db.get(User, session.user_id)


def end_session(db: Session, settings: ApiSettings, token: str) -> None:
    db.execute(
        update(LoginSession)
        .where(
            LoginSession.token_hash == hash_token(settings, token),
            LoginSession.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(UTC))
    )
    db.commit()


def end_all_sessions(db: Session, user_id: uuid.UUID) -> None:
    db.execute(
        update(LoginSession)
        .where(LoginSession.user_id == user_id, LoginSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    db.commit()
