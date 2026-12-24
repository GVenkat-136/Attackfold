from sqlalchemy.orm import Session

from app.models import User
from app.schemas.auth import MeResponse, UserSummary
from app.services.hubs import list_hubs


def describe_user(db: Session, user: User) -> MeResponse:
    """Returns only the Hubs this user is a member of."""
    return MeResponse(
        user=UserSummary(id=user.id, email=user.email, name=user.name, avatar_url=user.avatar_url),
        hubs=list_hubs(db, user.id),
    )
