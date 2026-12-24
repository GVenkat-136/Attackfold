import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Hub, HubMember, Plan

TRIAL_LENGTH = timedelta(days=14)


def effective_plan(plan_name: str, trial_ends_at: datetime | None) -> tuple[str, datetime | None]:
    """A Hub whose trial has ended is on Free, whatever plan the trial used."""
    if trial_ends_at is not None and trial_ends_at <= datetime.now(UTC):
        return "free", None
    return plan_name, trial_ends_at


def plan_for_new_hub(db: Session, user_id: uuid.UUID) -> tuple[uuid.UUID, datetime | None]:
    """The first Hub starts the trial. Later Hubs share its end date."""
    first = db.scalars(
        select(Hub)
        .join(HubMember, HubMember.hub_id == Hub.id)
        .where(HubMember.user_id == user_id, HubMember.is_billing_owner)
        .order_by(Hub.created_at)
        .limit(1)
    ).first()
    now = datetime.now(UTC)
    ends: datetime | None
    if first is None:
        ends = now + TRIAL_LENGTH
    else:
        ends = first.trial_ends_at if first.trial_ends_at and first.trial_ends_at > now else None
    name = "pro" if ends else "free"
    return db.scalars(select(Plan.id).where(Plan.name == name)).one(), ends
