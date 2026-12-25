import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import HubAccess
from app.schemas.hubs import HubDetail, HubSummary, PersonSummary
from app.services.audit import record
from app.services.plans import effective_plan, plan_for_new_hub
from shared.db import Hub, HubMember, Plan, Role, Scope, ScopeMember, User


def list_hubs(db: Session, user_id: uuid.UUID) -> list[HubSummary]:
    rows = db.execute(
        select(Hub, HubMember.role, Plan.name)
        .join(HubMember, HubMember.hub_id == Hub.id)
        .join(Plan, Plan.id == Hub.plan_id)
        .where(HubMember.user_id == user_id)
        .order_by(Hub.created_at)
    ).all()
    summaries = []
    for hub, role, plan_name in rows:
        plan, trial_ends_at = effective_plan(plan_name, hub.trial_ends_at)
        summaries.append(
            HubSummary(id=hub.id, name=hub.name, role=role, plan=plan, trial_ends_at=trial_ends_at)
        )
    return summaries


def describe_hub(db: Session, access: HubAccess) -> HubDetail:
    plan_name = db.scalars(select(Plan.name).where(Plan.id == access.hub.plan_id)).one()
    plan, trial_ends_at = effective_plan(plan_name, access.hub.trial_ends_at)
    return HubDetail(
        id=access.hub.id,
        name=access.hub.name,
        role=access.role,
        plan=plan,
        trial_ends_at=trial_ends_at,
        can_create_scope=access.can_create_scope,
        can_rename=access.can_rename,
    )


HUBS_PER_PERSON = 3


class TooManyHubs(Exception):
    pass


def check_hub_limit(db: Session, user_id: uuid.UUID) -> None:
    # Locking the person stops two requests from both taking the last place.
    db.scalars(select(User.id).where(User.id == user_id).with_for_update()).one()
    owned = db.scalar(
        select(func.count(HubMember.id)).where(
            HubMember.user_id == user_id, HubMember.is_billing_owner
        )
    )
    if (owned or 0) >= HUBS_PER_PERSON:
        raise TooManyHubs


def add_hub(db: Session, user_id: uuid.UUID, name: str) -> Hub:
    """Adds a Hub owned by this user to the current transaction."""
    plan_id, trial_ends_at = plan_for_new_hub(db, user_id)
    hub = Hub(name=name, plan_id=plan_id, trial_ends_at=trial_ends_at)
    db.add(hub)
    db.flush()
    db.add(HubMember(hub_id=hub.id, user_id=user_id, role=Role.OWNER, is_billing_owner=True))
    record(db, user_id, "hub.created", "hub", hub.id)
    record(db, user_id, "hub.role_granted.owner", "user", user_id, {"hub_id": str(hub.id)})
    return hub


def can_list_people(db: Session, user_id: uuid.UUID, access: HubAccess) -> bool:
    """Only someone who manages members somewhere in the Hub needs the list."""
    if access.role is Role.OWNER:
        return True
    owned = db.scalar(
        select(ScopeMember.id)
        .join(Scope, Scope.id == ScopeMember.scope_id)
        .where(
            Scope.hub_id == access.hub.id,
            ScopeMember.user_id == user_id,
            ScopeMember.role == Role.OWNER,
        )
        .limit(1)
    )
    return owned is not None


def list_people(db: Session, hub_id: uuid.UUID) -> list[PersonSummary]:
    users = db.scalars(
        select(User)
        .join(HubMember, HubMember.user_id == User.id)
        .where(HubMember.hub_id == hub_id)
        .order_by(User.name)
    ).all()
    return [
        PersonSummary(user_id=u.id, name=u.name, email=u.email, avatar_url=u.avatar_url)
        for u in users
    ]
