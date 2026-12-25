import uuid

from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import CurrentUser, Database, require_same_origin
from app.core.permissions import asset_access, hub_access, not_found, require, scope_access
from app.core.queue import Queue
from app.schemas.sweeps import FindingSummary, SweepDetail, SweepSummary
from app.services import sweeps
from shared.db import Asset, Sweep

router = APIRouter(prefix="/api/v1")
SAME_ORIGIN = [Depends(require_same_origin)]


@router.post("/assets/{asset_id}/sweeps", status_code=201, dependencies=SAME_ORIGIN)
def start_sweep(asset_id: uuid.UUID, user: CurrentUser, db: Database, queue: Queue) -> SweepDetail:
    asset, access = asset_access(db, user, asset_id)
    require(access.can_manage_assets, "Your role in this Scope is read only.")
    try:
        sweep = sweeps.start_sweep(db, user.id, asset, access, queue)
    except sweeps.CannotSweep as error:
        raise HTTPException(409, str(error)) from error
    except sweeps.LimitReached as error:
        raise HTTPException(403, str(error)) from error
    except sweeps.QueueDown as error:
        raise HTTPException(503, "We could not start the Sweep. Try again shortly.") from error
    return sweeps.describe_sweep(db, sweep, access)


@router.get("/assets/{asset_id}/sweeps")
def list_asset_sweeps(asset_id: uuid.UUID, user: CurrentUser, db: Database) -> list[SweepSummary]:
    asset, _ = asset_access(db, user, asset_id)
    return sweeps.asset_sweeps(db, asset.id)


@router.get("/sweeps/{sweep_id}")
def read_sweep(sweep_id: uuid.UUID, user: CurrentUser, db: Database) -> SweepDetail:
    sweep = db.get(Sweep, sweep_id)
    if sweep is None:
        raise not_found()
    asset = db.get_one(Asset, sweep.asset_id)
    return sweeps.describe_sweep(db, sweep, scope_access(db, user, asset.scope_id))


@router.get("/hubs/{hub_id}/sweeps")
def list_hub_sweeps(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[SweepSummary]:
    return sweeps.hub_sweeps(db, user.id, hub_access(db, user, hub_id))


@router.get("/hubs/{hub_id}/findings")
def list_hub_findings(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[FindingSummary]:
    return sweeps.hub_findings(db, user.id, hub_access(db, user, hub_id))
