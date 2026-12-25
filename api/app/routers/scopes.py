import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import CurrentUser, Database, require_same_origin
from app.core.permissions import ScopeAccess, require, scope_access
from app.schemas.scopes import (
    ContactOption,
    ScopeDetail,
    ScopeMemberRequest,
    ScopeMemberSummary,
    ScopeRequest,
)
from app.services import scopes
from shared.db import User

router = APIRouter(prefix="/api/v1/scopes")
SAME_ORIGIN = [Depends(require_same_origin)]


def managed_scope(db: Database, user: User, scope_id: uuid.UUID) -> ScopeAccess:
    access = scope_access(db, user, scope_id)
    require(access.can_manage_members, "Only an Owner can manage members of this Scope.")
    return access


@contextmanager
def scope_errors() -> Iterator[None]:
    try:
        yield
    except scopes.NameTaken as error:
        raise HTTPException(409, "This Hub already has a Scope with that name.") from error
    except scopes.NotAContact as error:
        raise HTTPException(409, "The security contact must be a member of this Scope.") from error


@contextmanager
def member_errors() -> Iterator[None]:
    try:
        yield
    except scopes.NotInHub as error:
        raise HTTPException(404, "That person is not in this Hub.") from error
    except scopes.HubOwnerIsFixed as error:
        raise HTTPException(409, "A Hub Owner is always an Owner of every Scope.") from error


@router.get("/{scope_id}")
def read_scope(scope_id: uuid.UUID, user: CurrentUser, db: Database) -> ScopeDetail:
    return scopes.describe_scope(db, scope_access(db, user, scope_id))


@router.patch("/{scope_id}", dependencies=SAME_ORIGIN)
def update_scope(
    scope_id: uuid.UUID, body: ScopeRequest, user: CurrentUser, db: Database
) -> ScopeDetail:
    access = scope_access(db, user, scope_id)
    require(access.can_rename, "Your role in this Scope is read only.")
    with scope_errors():
        scopes.update_scope(db, user.id, access, body)
    return scopes.describe_scope(db, access)


@router.delete("/{scope_id}", status_code=204, dependencies=SAME_ORIGIN)
def delete_scope(scope_id: uuid.UUID, user: CurrentUser, db: Database) -> None:
    access = scope_access(db, user, scope_id)
    require(access.can_delete, "Only an Owner can delete this Scope.")
    try:
        scopes.delete_scope(db, user.id, access)
    except scopes.SweepRunning as error:
        message = "A Sweep in this Scope is still running. Delete the Scope after it ends."
        raise HTTPException(409, message) from error


@router.get("/{scope_id}/contacts")
def list_contacts(scope_id: uuid.UUID, user: CurrentUser, db: Database) -> list[ContactOption]:
    access = scope_access(db, user, scope_id)
    require(access.can_rename, "Your role in this Scope is read only.")
    return scopes.contacts(db, access.scope)


@router.get("/{scope_id}/members")
def list_members(scope_id: uuid.UUID, user: CurrentUser, db: Database) -> list[ScopeMemberSummary]:
    return scopes.list_members(db, managed_scope(db, user, scope_id))


@router.put("/{scope_id}/members/{member_id}", status_code=204, dependencies=SAME_ORIGIN)
def set_member(
    scope_id: uuid.UUID,
    member_id: uuid.UUID,
    body: ScopeMemberRequest,
    user: CurrentUser,
    db: Database,
) -> None:
    access = managed_scope(db, user, scope_id)
    with member_errors():
        scopes.set_member(db, user.id, access, member_id, body.role)


@router.delete("/{scope_id}/members/{member_id}", status_code=204, dependencies=SAME_ORIGIN)
def remove_member(
    scope_id: uuid.UUID, member_id: uuid.UUID, user: CurrentUser, db: Database
) -> None:
    access = managed_scope(db, user, scope_id)
    with member_errors():
        scopes.remove_member(db, user.id, access, member_id)
