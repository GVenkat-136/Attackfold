import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import CurrentUser, Database, require_same_origin
from app.core.permissions import hub_access, require
from app.schemas.common import NameRequest
from app.schemas.hubs import HubDetail, HubSummary, PersonSummary
from app.schemas.scopes import ScopeDetail, ScopeRequest, ScopeSummary
from app.services import hubs, scopes
from app.services.audit import record

router = APIRouter(prefix="/api/v1/hubs")
SAME_ORIGIN = [Depends(require_same_origin)]


@router.get("")
def list_hubs(user: CurrentUser, db: Database) -> list[HubSummary]:
    return hubs.list_hubs(db, user.id)


@router.post("", status_code=201, dependencies=SAME_ORIGIN)
def create_hub(body: NameRequest, user: CurrentUser, db: Database) -> HubDetail:
    try:
        hubs.check_hub_limit(db, user.id)
    except hubs.TooManyHubs as error:
        message = f"You can own up to {hubs.HUBS_PER_PERSON} Hubs."
        raise HTTPException(403, message) from error
    hub = hubs.add_hub(db, user.id, body.name)
    db.commit()
    return hubs.describe_hub(db, hub_access(db, user, hub.id))


@router.get("/{hub_id}")
def read_hub(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> HubDetail:
    return hubs.describe_hub(db, hub_access(db, user, hub_id))


@router.patch("/{hub_id}", dependencies=SAME_ORIGIN)
def rename_hub(hub_id: uuid.UUID, body: NameRequest, user: CurrentUser, db: Database) -> HubDetail:
    access = hub_access(db, user, hub_id)
    require(access.can_rename, "Only a Hub Owner can rename the Hub.")
    access.hub.name = body.name
    record(db, user.id, "hub.renamed", "hub", access.hub.id)
    db.commit()
    return hubs.describe_hub(db, access)


@router.get("/{hub_id}/members")
def list_people(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[PersonSummary]:
    access = hub_access(db, user, hub_id)
    require(hubs.can_list_people(db, user.id, access), "Only an Owner can see this list.")
    return hubs.list_people(db, hub_id)


@router.get("/{hub_id}/scopes")
def list_scopes(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[ScopeSummary]:
    return scopes.list_scopes(db, user.id, hub_access(db, user, hub_id))


@router.post("/{hub_id}/scopes", status_code=201, dependencies=SAME_ORIGIN)
def create_scope(
    hub_id: uuid.UUID, body: ScopeRequest, user: CurrentUser, db: Database
) -> ScopeDetail:
    access = hub_access(db, user, hub_id)
    require(access.can_create_scope, "Only an Owner or Operator can create a Scope.")
    try:
        created = scopes.create_scope(db, user.id, access, body)
    except scopes.NameTaken as error:
        raise HTTPException(409, "This Hub already has a Scope with that name.") from error
    except scopes.NotAContact as error:
        raise HTTPException(409, "The security contact must be a member of this Scope.") from error
    return scopes.describe_scope(db, created)
