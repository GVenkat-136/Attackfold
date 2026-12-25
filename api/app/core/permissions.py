"""Every Hub and Scope access decision is made here."""

import uuid
from dataclasses import dataclass

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from shared.db import Asset, Hub, HubMember, Role, Scope, ScopeMember, Target, User


def not_found() -> HTTPException:
    # The same answer for "does not exist" and "not yours", so ids reveal nothing.
    return HTTPException(status_code=404, detail="We could not find that page.")


@dataclass
class HubAccess:
    hub: Hub
    role: Role

    @property
    def can_create_scope(self) -> bool:
        return self.role in (Role.OWNER, Role.OPERATOR)

    @property
    def can_rename(self) -> bool:
        return self.role is Role.OWNER


@dataclass
class ScopeAccess:
    scope: Scope
    hub: Hub
    role: Role

    @property
    def can_rename(self) -> bool:
        return self.role in (Role.OWNER, Role.OPERATOR)

    @property
    def can_manage_assets(self) -> bool:
        return self.role in (Role.OWNER, Role.OPERATOR)

    @property
    def can_manage_members(self) -> bool:
        return self.role is Role.OWNER

    @property
    def can_delete(self) -> bool:
        return self.role is Role.OWNER


def hub_role(db: Session, user_id: uuid.UUID, hub_id: uuid.UUID) -> Role | None:
    return db.scalar(
        select(HubMember.role).where(HubMember.hub_id == hub_id, HubMember.user_id == user_id)
    )


def hub_access(db: Session, user: User, hub_id: uuid.UUID) -> HubAccess:
    role = hub_role(db, user.id, hub_id)
    hub = db.get(Hub, hub_id) if role else None
    if role is None or hub is None:
        raise not_found()
    return HubAccess(hub, role)


def scope_access(db: Session, user: User, scope_id: uuid.UUID) -> ScopeAccess:
    scope = db.get(Scope, scope_id)
    if scope is None:
        raise not_found()
    access = hub_access(db, user, scope.hub_id)
    if access.role is Role.OWNER:
        return ScopeAccess(scope, access.hub, Role.OWNER)
    # Inside a Scope, the Scope role replaces the Hub role.
    role = db.scalar(
        select(ScopeMember.role).where(
            ScopeMember.scope_id == scope.id, ScopeMember.user_id == user.id
        )
    )
    if role is None:
        owners = db.scalars(
            select(User.name)
            .join(HubMember, HubMember.user_id == User.id)
            .where(HubMember.hub_id == scope.hub_id, HubMember.role == Role.OWNER)
            .order_by(User.name)
        ).all()
        raise HTTPException(
            status_code=403,
            detail=f"You are not a member of this Scope. Ask {' or '.join(owners)} to add you.",
        )
    return ScopeAccess(scope, access.hub, role)


def asset_access(db: Session, user: User, asset_id: uuid.UUID) -> tuple[Asset, ScopeAccess]:
    """Asset access is its Scope's access. There are no Asset-level permissions."""
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise not_found()
    return asset, scope_access(db, user, asset.scope_id)


def target_access(
    db: Session, user: User, target_id: uuid.UUID
) -> tuple[Target, Asset, ScopeAccess]:
    target = db.get(Target, target_id)
    if target is None:
        raise not_found()
    asset, access = asset_access(db, user, target.asset_id)
    return target, asset, access


def require(allowed: bool, message: str) -> None:
    if not allowed:
        raise HTTPException(status_code=403, detail=message)
