import uuid

from fastapi import APIRouter

from app.auth.dependencies import CurrentUser, Database
from app.core.permissions import hub_access
from app.schemas.overview import ActivityEntry, HubAsset
from app.services import overview

router = APIRouter(prefix="/api/v1/hubs/{hub_id}")


@router.get("/assets")
def list_hub_assets(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[HubAsset]:
    return overview.hub_assets(db, user.id, hub_access(db, user, hub_id))


@router.get("/activity")
def list_activity(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[ActivityEntry]:
    return overview.activity(db, user.id, hub_access(db, user, hub_id))
