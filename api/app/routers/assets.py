import uuid
from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import CurrentUser, Database, require_same_origin
from app.core.permissions import (
    ScopeAccess,
    asset_access,
    require,
    scope_access,
    target_access,
)
from app.core.queue import Queue
from app.schemas.assets import (
    AssetCreate,
    AssetDetail,
    AssetProfile,
    AssetSummary,
    AssetUpdate,
    NewAsset,
    TargetFields,
    TargetRequest,
    VerificationRequest,
)
from app.services import assets, targets
from shared.db import Asset, Target

router = APIRouter(prefix="/api/v1")
SAME_ORIGIN = [Depends(require_same_origin)]


@contextmanager
def asset_errors() -> Iterator[None]:
    try:
        yield
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    except assets.NameTaken as error:
        raise HTTPException(409, "This Scope already has an Asset with that name.") from error
    except assets.LimitReached as error:
        raise HTTPException(403, str(error)) from error
    except assets.TooManyChecks as error:
        raise HTTPException(429, str(error)) from error
    except assets.NoProofNeeded as error:
        raise HTTPException(409, "This kind of Asset needs no ownership proof.") from error
    except assets.Duplicate as error:
        raise HTTPException(409, "This Asset already has that target.") from error
    except targets.Refused as error:
        raise HTTPException(409, str(error)) from error
    except assets.QueueDown as error:
        raise HTTPException(503, "We could not start the check. Try again shortly.") from error


def require_manage(access: ScopeAccess) -> None:
    require(access.can_manage_assets, "Your role in this Scope is read only.")


def managed_asset(
    db: Database, user: CurrentUser, asset_id: uuid.UUID
) -> tuple[Asset, ScopeAccess]:
    asset, access = asset_access(db, user, asset_id)
    require_manage(access)
    return asset, access


@router.get("/scopes/{scope_id}/assets")
def list_assets(scope_id: uuid.UUID, user: CurrentUser, db: Database) -> list[AssetSummary]:
    return assets.list_assets(db, scope_access(db, user, scope_id).scope.id)


@router.post("/scopes/{scope_id}/assets", status_code=201, dependencies=SAME_ORIGIN)
def create_asset(
    scope_id: uuid.UUID, body: AssetCreate, user: CurrentUser, db: Database
) -> AssetDetail:
    access = scope_access(db, user, scope_id)
    require_manage(access)
    with asset_errors():
        return assets.describe(db, assets.create_asset(db, user.id, access, body), access)


@router.get("/assets/{asset_id}")
def read_asset(asset_id: uuid.UUID, user: CurrentUser, db: Database) -> AssetDetail:
    return assets.describe(db, *asset_access(db, user, asset_id))


@router.patch("/assets/{asset_id}", dependencies=SAME_ORIGIN)
def update_asset(
    asset_id: uuid.UUID, body: AssetUpdate, user: CurrentUser, db: Database
) -> AssetDetail:
    asset, access = managed_asset(db, user, asset_id)
    with asset_errors():
        assets.update_asset(db, user.id, asset, body)
    return assets.describe(db, asset, access)


@router.delete("/assets/{asset_id}", status_code=204, dependencies=SAME_ORIGIN)
def delete_asset(asset_id: uuid.UUID, user: CurrentUser, db: Database) -> None:
    asset, _ = managed_asset(db, user, asset_id)
    try:
        assets.delete_asset(db, user.id, asset)
    except assets.SweepRunning as error:
        message = "A Sweep of this Asset is still running. Delete it after the Sweep ends."
        raise HTTPException(409, message) from error


@router.post("/assets/{asset_id}/verification", status_code=202, dependencies=SAME_ORIGIN)
def verify_asset(
    asset_id: uuid.UUID,
    body: VerificationRequest,
    user: CurrentUser,
    db: Database,
    queue: Queue,
) -> AssetDetail:
    asset, access = managed_asset(db, user, asset_id)
    with asset_errors():
        assets.request_verification(db, user.id, asset, asset.primary, body.method, queue)
    return assets.describe(db, asset, access)


@router.post("/scopes/{scope_id}/assets/setup", status_code=201, dependencies=SAME_ORIGIN)
def set_up_asset(
    scope_id: uuid.UUID, body: NewAsset, user: CurrentUser, db: Database
) -> AssetDetail:
    access = scope_access(db, user, scope_id)
    require_manage(access)
    with asset_errors():
        return assets.describe(db, targets.create(db, user.id, access, body), access)


@router.patch("/assets/{asset_id}/profile", dependencies=SAME_ORIGIN)
def update_profile(
    asset_id: uuid.UUID, body: AssetProfile, user: CurrentUser, db: Database
) -> AssetDetail:
    asset, access = managed_asset(db, user, asset_id)
    with asset_errors():
        targets.edit_profile(db, user.id, asset, body)
    return assets.describe(db, asset, access)


@router.post("/assets/{asset_id}/targets", status_code=201, dependencies=SAME_ORIGIN)
def add_target(
    asset_id: uuid.UUID, body: TargetRequest, user: CurrentUser, db: Database
) -> AssetDetail:
    asset, access = managed_asset(db, user, asset_id)
    with asset_errors():
        targets.add(db, user.id, access, asset, body)
    return assets.describe(db, asset, access)


def managed_target(
    db: Database, user: CurrentUser, target_id: uuid.UUID
) -> tuple[Target, Asset, ScopeAccess]:
    target, asset, access = target_access(db, user, target_id)
    require_manage(access)
    return target, asset, access


@router.patch("/targets/{target_id}", dependencies=SAME_ORIGIN)
def update_target(
    target_id: uuid.UUID, body: TargetFields, user: CurrentUser, db: Database
) -> AssetDetail:
    target, asset, access = managed_target(db, user, target_id)
    with asset_errors():
        targets.change(db, user.id, asset, target, body)
    return assets.describe(db, asset, access)


@router.delete("/targets/{target_id}", dependencies=SAME_ORIGIN)
def delete_target(target_id: uuid.UUID, user: CurrentUser, db: Database) -> AssetDetail:
    target, asset, access = managed_target(db, user, target_id)
    with asset_errors():
        targets.remove(db, user.id, asset, target)
    return assets.describe(db, asset, access)


@router.post("/targets/{target_id}/verification", status_code=202, dependencies=SAME_ORIGIN)
def verify_target(
    target_id: uuid.UUID,
    body: VerificationRequest,
    user: CurrentUser,
    db: Database,
    queue: Queue,
) -> AssetDetail:
    target, asset, access = managed_target(db, user, target_id)
    with asset_errors():
        assets.request_verification(db, user.id, asset, target, body.method, queue)
    return assets.describe(db, asset, access)
