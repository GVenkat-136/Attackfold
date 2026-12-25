import uuid
from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.permissions import HubAccess, ScopeAccess, hub_role
from app.schemas.scopes import (
    ContactOption,
    ScopeDetail,
    ScopeMemberSummary,
    ScopeRequest,
    ScopeSummary,
)
from app.services.audit import record
from shared.db import Asset, HubMember, Role, Scope, ScopeMember, Sweep, User
from shared.sweeps import is_active


class SweepRunning(Exception):
    pass


class NameTaken(Exception):
    pass


class NotInHub(Exception):
    pass


class HubOwnerIsFixed(Exception):
    pass


class NotAContact(Exception):
    pass


def _summary(scope: Scope, role: Role) -> ScopeSummary:
    return ScopeSummary(id=scope.id, name=scope.name, role=role, criticality=scope.criticality)


def contacts(db: Session, scope: Scope) -> list[ContactOption]:
    """The people in the Scope: its members, and the Hub Owners."""
    members = select(ScopeMember.user_id).where(ScopeMember.scope_id == scope.id)
    owners = select(HubMember.user_id).where(
        HubMember.hub_id == scope.hub_id, HubMember.role == Role.OWNER
    )
    query = select(User.id, User.name).where(or_(User.id.in_(members), User.id.in_(owners)))
    return [ContactOption(id=i, name=name) for i, name in db.execute(query.order_by(User.name))]


def _apply(db: Session, scope: Scope, body: ScopeRequest) -> list[str]:
    """Sets what the request mentions and says which of those actually changed."""
    values = body.model_dump(mode="json", exclude_unset=True)
    if "contact_id" in values:
        values["contact_id"] = body.contact_id
        newly_named = body.contact_id and body.contact_id != scope.contact_id
        if newly_named and body.contact_id not in {person.id for person in contacts(db, scope)}:
            db.rollback()
            raise NotAContact
    changed = [name for name, value in values.items() if getattr(scope, name) != value]
    for name in changed:
        setattr(scope, name, values[name])
    return changed


def list_scopes(db: Session, user_id: uuid.UUID, access: HubAccess) -> list[ScopeSummary]:
    """A Hub Owner sees every Scope. Everyone else sees the ones they were added to."""
    if access.role is Role.OWNER:
        scopes = db.scalars(
            select(Scope).where(Scope.hub_id == access.hub.id).order_by(Scope.name)
        ).all()
        return [_summary(s, Role.OWNER) for s in scopes]
    rows = db.execute(
        select(Scope, ScopeMember.role)
        .join(ScopeMember, ScopeMember.scope_id == Scope.id)
        .where(Scope.hub_id == access.hub.id, ScopeMember.user_id == user_id)
        .order_by(Scope.name)
    ).all()
    return [_summary(s, role) for s, role in rows]


def describe_scope(db: Session, access: ScopeAccess) -> ScopeDetail:
    scope = access.scope
    contact = db.get(User, scope.contact_id) if scope.contact_id else None
    return ScopeDetail(
        **_summary(scope, access.role).model_dump(),
        hub_id=access.hub.id,
        hub_name=access.hub.name,
        can_rename=access.can_rename,
        can_manage_members=access.can_manage_members,
        can_manage_assets=access.can_manage_assets,
        can_delete=access.can_delete,
        description=scope.description,
        lifecycle=scope.lifecycle,
        data_types=scope.data_types,
        compliance=scope.compliance,
        tags=scope.tags,
        contact_id=scope.contact_id,
        contact_name=contact.name if contact else None,
    )


def _save_name(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise NameTaken from error


def _lock(db: Session, scope: Scope) -> None:
    """Holds the Scope and reads it again, so naming a contact and removing them take turns."""
    db.refresh(scope, with_for_update={"key_share": True})


def create_scope(
    db: Session, user_id: uuid.UUID, access: HubAccess, body: ScopeRequest
) -> ScopeAccess:
    scope = Scope(hub_id=access.hub.id, name=body.name)
    db.add(scope)
    _save_name(db)
    db.add(ScopeMember(scope_id=scope.id, user_id=user_id, role=Role.OWNER))
    db.flush()
    _apply(db, scope, body)
    record(db, user_id, "scope.created", "scope", scope.id)
    detail = {"scope_id": str(scope.id), "role": Role.OWNER.value}
    record(db, user_id, "scope.member_added", "user", user_id, detail)
    db.commit()
    return ScopeAccess(scope, access.hub, Role.OWNER)


def update_scope(db: Session, user_id: uuid.UUID, access: ScopeAccess, body: ScopeRequest) -> None:
    _lock(db, access.scope)
    changed = _apply(db, access.scope, body)
    _save_name(db)
    if "name" in changed:
        record(db, user_id, "scope.renamed", "scope", access.scope.id)
    if set(changed) - {"name"}:
        detail = {"fields": ", ".join(sorted(set(changed) - {"name"}))}
        record(db, user_id, "scope.updated", "scope", access.scope.id, detail)
    db.commit()


def list_members(db: Session, access: ScopeAccess) -> list[ScopeMemberSummary]:
    owners = db.scalars(
        select(HubMember.user_id).where(
            HubMember.hub_id == access.hub.id, HubMember.role == Role.OWNER
        )
    ).all()
    roles: dict[uuid.UUID, Role] = {
        user_id: role
        for user_id, role in db.execute(
            select(ScopeMember.user_id, ScopeMember.role).where(
                ScopeMember.scope_id == access.scope.id
            )
        )
    }
    roles.update(dict.fromkeys(owners, Role.OWNER))
    users = db.scalars(select(User).where(User.id.in_(roles)).order_by(User.name)).all()
    return [
        ScopeMemberSummary(
            user_id=u.id,
            name=u.name,
            email=u.email,
            avatar_url=u.avatar_url,
            role=roles[u.id],
            is_hub_owner=u.id in owners,
        )
        for u in users
    ]


def _changeable_member(
    db: Session, access: ScopeAccess, member_id: uuid.UUID
) -> ScopeMember | None:
    role = hub_role(db, member_id, access.hub.id)
    if role is None:
        raise NotInHub
    if role is Role.OWNER:
        raise HubOwnerIsFixed
    return db.scalar(
        select(ScopeMember).where(
            ScopeMember.scope_id == access.scope.id, ScopeMember.user_id == member_id
        )
    )


def set_member(
    db: Session, actor_id: uuid.UUID, access: ScopeAccess, member_id: uuid.UUID, role: Role
) -> None:
    member = _changeable_member(db, access, member_id)
    if member is None:
        action = "scope.member_added"
        db.add(ScopeMember(scope_id=access.scope.id, user_id=member_id, role=role))
    elif member.role is not role:
        action = "scope.member_role_changed"
        member.role = role
    else:
        return
    detail = {"scope_id": str(access.scope.id), "role": role.value}
    record(db, actor_id, action, "user", member_id, detail)
    db.commit()


def remove_member(
    db: Session, actor_id: uuid.UUID, access: ScopeAccess, member_id: uuid.UUID
) -> None:
    _lock(db, access.scope)
    member = _changeable_member(db, access, member_id)
    if member is None:
        return
    db.delete(member)
    if access.scope.contact_id == member_id:
        access.scope.contact_id = None
    detail = {"scope_id": str(access.scope.id)}
    record(db, actor_id, "scope.member_removed", "user", member_id, detail)
    db.commit()


def delete_scope(db: Session, user_id: uuid.UUID, access: ScopeAccess) -> None:
    """Removes the Scope with everything in it. The audit log keeps what happened."""
    scope = access.scope
    # A full lock, so no Asset can be added while this one goes.
    db.refresh(scope, with_for_update=True)
    # Starting a Sweep locks its Asset, so none can start after this.
    assets = db.scalars(
        select(Asset.id).where(Asset.scope_id == scope.id).order_by(Asset.id).with_for_update()
    ).all()
    running = select(Sweep.id).where(Sweep.asset_id.in_(assets), is_active(datetime.now(UTC)))
    if db.scalar(running.limit(1)):
        db.rollback()  # Lets go of the locks straight away.
        raise SweepRunning
    record(db, user_id, "scope.deleted", "scope", scope.id, {"assets": str(len(assets))})
    db.delete(scope)
    db.commit()
