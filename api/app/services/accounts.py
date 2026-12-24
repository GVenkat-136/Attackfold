from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AuditLog, Identity, User
from app.services.hubs import add_hub

PROVIDER = "google"


class EmailInUse(Exception):
    """The email belongs to an account that uses a different Google identity."""


def _find_by_identity(db: Session, subject: str) -> User | None:
    return db.scalar(
        select(User)
        .join(Identity, Identity.user_id == User.id)
        .where(Identity.provider == PROVIDER, Identity.provider_user_id == subject)
    )


def safe_avatar_url(picture: object) -> str | None:
    """Accepts only Google's own image host, so no other address reaches the browser."""
    if not isinstance(picture, str) or len(picture) > 2048:
        return None
    url = urlsplit(picture)
    is_google = (url.hostname or "").endswith(".googleusercontent.com")
    return picture if url.scheme == "https" and is_google else None


def _refresh_email(db: Session, user: User, email: str) -> None:
    """Keeps the email current. An address another account holds is left alone."""
    if user.email == email or db.scalar(select(User.id).where(User.email == email)):
        return
    db.add(
        AuditLog(
            actor_id=user.id, action="user.email_changed", target_type="user", target_id=user.id
        )
    )
    user.email = email
    db.commit()


def _create_account(
    db: Session, subject: str, email: str, name: str, avatar_url: str | None
) -> User:
    """Creates the user, identity and default Hub in one transaction."""
    user = User(email=email, name=name, avatar_url=avatar_url)
    db.add(user)
    db.flush()
    db.add(Identity(user_id=user.id, provider=PROVIDER, provider_user_id=subject))

    add_hub(db, user.id, f"{name[:90]}'s Hub")
    db.commit()
    return user


def sign_in_google(
    db: Session, subject: str, email: str, name: str, picture: object = None
) -> User:
    """Finds the account by Google's stable id, never by email, or creates it."""
    email = email.strip().lower()
    name = name.strip()[:200] or email.split("@")[0]
    avatar_url = safe_avatar_url(picture)

    user = _find_by_identity(db, subject)
    if user is not None:
        if user.avatar_url != avatar_url:
            user.avatar_url = avatar_url
            db.commit()
        _refresh_email(db, user, email)
        return user
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise EmailInUse
    try:
        return _create_account(db, subject, email, name, avatar_url)
    except IntegrityError:
        # Two first sign-ins at once: the other one created the account.
        db.rollback()
        user = _find_by_identity(db, subject)
        if user is None:
            raise
        return user
