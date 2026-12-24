import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.permissions import HubAccess, ScopeAccess, hub_role
from app.schemas.scopes import ScopeDetail, ScopeMemberSummary, ScopeSummary
from app.services.audit import record
from shared.db import HubMember, Role, Scope, ScopeMember, User


class NameTaken(Exception):
    pass


class NotInHub(Exception):
    pass


class HubOwnerIsFixed(Exception):
    pass


def list_scopes(db: Session, user_id: uuid.UUID, access: HubAccess) -> list[ScopeSummary]:
    """A Hub Owner sees every Scope. Everyone else sees the ones they were added to."""
    if access.role is Role.OWNER:
        scopes = db.scalars(
            select(Scope).where(Scope.hub_id == access.hub.id).order_by(Scope.name)
        ).all()
        return [ScopeSummary(id=s.id, name=s.name, role=Role.OWNER) for s in scopes]
    rows = db.execute(
        select(Scope, ScopeMember.role)
        .join(ScopeMember, ScopeMember.scope_id == Scope.id)
        .where(Scope.hub_id == access.hub.id, ScopeMember.user_id == user_id)
        .order_by(Scope.name)
    ).all()
    return [ScopeSummary(id=s.id, name=s.name, role=role) for s, role in rows]


def describe_scope(access: ScopeAccess) -> ScopeDetail:
    return ScopeDetail(
        id=access.scope.id,
        name=access.scope.name,
        role=access.role,
        hub_id=access.hub.id,
        hub_name=access.hub.name,
        can_rename=access.can_rename,
        can_manage_members=access.can_manage_members,
        can_manage_assets=access.can_manage_assets,
    )


def _save_name(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise NameTaken from error


def create_scope(db: Session, user_id: uuid.UUID, access: HubAccess, name: str) -> ScopeAccess:
    scope = Scope(hub_id=access.hub.id, name=name)
    db.add(scope)
    _save_name(db)
    db.add(ScopeMember(scope_id=scope.id, user_id=user_id, role=Role.OWNER))
    record(db, user_id, "scope.created", "scope", scope.id)
    detail = {"scope_id": str(scope.id), "role": Role.OWNER.value}
    record(db, user_id, "scope.member_added", "user", user_id, detail)
    db.commit()
    return ScopeAccess(scope, access.hub, Role.OWNER)


def rename_scope(db: Session, user_id: uuid.UUID, access: ScopeAccess, name: str) -> None:
    access.scope.name = name
    _save_name(db)
    record(db, user_id, "scope.renamed", "scope", access.scope.id)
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
    member = _changeable_member(db, access, member_id)
    if member is None:
        return
    db.delete(member)
    detail = {"scope_id": str(access.scope.id)}
    record(db, actor_id, "scope.member_removed", "user", member_id, detail)
    db.commit()
