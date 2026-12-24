from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Hub, HubMember, Plan, User
from app.schemas.auth import HubSummary, MeResponse, UserSummary


def describe_user(db: Session, user: User) -> MeResponse:
    """Returns only the Hubs this user is a member of."""
    rows = db.execute(
        select(Hub, HubMember.role, Plan.name)
        .join(HubMember, HubMember.hub_id == Hub.id)
        .join(Plan, Plan.id == Hub.plan_id)
        .where(HubMember.user_id == user.id)
        .order_by(Hub.created_at)
    ).all()
    return MeResponse(
        user=UserSummary(id=user.id, email=user.email, name=user.name, avatar_url=user.avatar_url),
        hubs=[
            HubSummary(
                id=hub.id, name=hub.name, role=role, plan=plan, trial_ends_at=hub.trial_ends_at
            )
            for hub, role, plan in rows
        ],
    )
