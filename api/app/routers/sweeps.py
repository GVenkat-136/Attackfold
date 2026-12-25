import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from app.auth.dependencies import CurrentUser, Database, require_same_origin
from app.core.permissions import (
    ScopeAccess,
    asset_access,
    hub_access,
    not_found,
    require,
    scope_access,
)
from app.core.queue import Queue
from app.schemas.branches import Branches, BranchRequest
from app.schemas.findings import AssetOption
from app.schemas.sweeps import (
    Comparison,
    FindingSummary,
    Inventory,
    SweepDetail,
    SweepRequest,
    SweepSummary,
    Versions,
)
from app.services import branches, comparison, inventory, sweeps, versions
from shared.db import Asset, Sweep
from shared.findings import FindingStatus, Severity

router = APIRouter(prefix="/api/v1")
SAME_ORIGIN = [Depends(require_same_origin)]


@contextmanager
def _refusals() -> Iterator[None]:
    """Turns the reasons a request is refused into responses."""
    try:
        yield
    except ValueError as error:
        raise HTTPException(400, str(error)) from error
    except sweeps.CannotSweep as error:
        raise HTTPException(409, str(error)) from error
    except sweeps.LimitReached as error:
        raise HTTPException(403, str(error)) from error
    except sweeps.QueueDown as error:
        raise HTTPException(503, "We could not reach the workers. Try again shortly.") from error


@router.post("/assets/{asset_id}/sweeps", status_code=201, dependencies=SAME_ORIGIN)
def start_sweeps(
    asset_id: uuid.UUID,
    user: CurrentUser,
    db: Database,
    queue: Queue,
    body: SweepRequest | None = None,
) -> list[SweepSummary]:
    asset, access = asset_access(db, user, asset_id)
    require(access.can_manage_assets, "Your role in this Scope is read only.")
    wanted = body.versions if body else []
    with _refusals():
        target_id = body.target_id if body else None
        created = sweeps.start_sweeps(db, user.id, asset, access, queue, wanted, target_id)
    return sweeps.summarise(db, created)


@router.get("/assets/{asset_id}/versions")
def read_versions(
    asset_id: uuid.UUID, user: CurrentUser, db: Database, target_id: uuid.UUID | None = None
) -> Versions:
    asset, _ = asset_access(db, user, asset_id)
    with _refusals():
        return versions.describe(db, sweeps.scan_target(asset, target_id))


@router.post("/assets/{asset_id}/versions", status_code=202, dependencies=SAME_ORIGIN)
def load_versions(
    asset_id: uuid.UUID,
    user: CurrentUser,
    db: Database,
    queue: Queue,
    target_id: uuid.UUID | None = None,
) -> Versions:
    asset, access = asset_access(db, user, asset_id)
    require(access.can_manage_assets, "Your role in this Scope is read only.")
    with _refusals():
        target = sweeps.scan_target(asset, target_id)
        versions.request(db, user.id, asset, target, queue)
    return versions.describe(db, target)


def _repository_scope(db: Database, user: CurrentUser, scope_id: uuid.UUID) -> ScopeAccess:
    access = scope_access(db, user, scope_id)
    require(access.can_manage_assets, "Your role in this Scope is read only.")
    return access


@router.get("/scopes/{scope_id}/branches")
def read_branches(scope_id: uuid.UUID, url: str, user: CurrentUser, db: Database) -> Branches:
    access = _repository_scope(db, user, scope_id)
    with _refusals():
        return branches.describe(db, access.scope.id, url)


@router.post("/scopes/{scope_id}/branches", status_code=202, dependencies=SAME_ORIGIN)
def load_branches(
    scope_id: uuid.UUID, body: BranchRequest, user: CurrentUser, db: Database, queue: Queue
) -> Branches:
    access = _repository_scope(db, user, scope_id)
    with _refusals():
        branches.request(db, user.id, access, body.url, queue)
        return branches.describe(db, access.scope.id, body.url)


@router.get("/assets/{asset_id}/comparison")
def compare_sweeps(
    asset_id: uuid.UUID, base: uuid.UUID, head: uuid.UUID, user: CurrentUser, db: Database
) -> Comparison:
    asset, access = asset_access(db, user, asset_id)
    first, second = db.get(Sweep, base), db.get(Sweep, head)
    if first is None or second is None or {first.asset_id, second.asset_id} != {asset.id}:
        raise not_found()
    try:
        editable = {asset.scope_id} if access.can_manage_assets else set()
        return comparison.compare(db, first, second, editable)
    except comparison.CannotCompare as error:
        raise HTTPException(409, str(error)) from error


@router.get("/assets/{asset_id}/sweeps")
def list_asset_sweeps(
    asset_id: uuid.UUID, user: CurrentUser, db: Database, target_id: uuid.UUID | None = None
) -> list[SweepSummary]:
    asset, _ = asset_access(db, user, asset_id)
    return sweeps.asset_sweeps(db, asset.id, target_id)


@router.get("/sweeps/{sweep_id}")
def read_sweep(sweep_id: uuid.UUID, user: CurrentUser, db: Database) -> SweepDetail:
    sweep = db.get(Sweep, sweep_id)
    if sweep is None:
        raise not_found()
    asset = db.get_one(Asset, sweep.asset_id)
    return sweeps.describe_sweep(db, sweep, scope_access(db, user, asset.scope_id))


@router.get("/sweeps/{sweep_id}/sbom")
def download_sbom(sweep_id: uuid.UUID, user: CurrentUser, db: Database) -> JSONResponse:
    sweep = db.get(Sweep, sweep_id)
    if sweep is None:
        raise not_found()
    scope_access(db, user, db.get_one(Asset, sweep.asset_id).scope_id)
    document = inventory.document_for(db, sweep.id)
    if document is None:
        raise not_found()
    # Always a download: its contents come from the scanned repository.
    headers = {"Content-Disposition": f'attachment; filename="sbom-{sweep.id}.cdx.json"'}
    return JSONResponse(document, headers=headers)


@router.get("/sweeps/{sweep_id}/components")
def read_components(sweep_id: uuid.UUID, user: CurrentUser, db: Database) -> Inventory:
    sweep = db.get(Sweep, sweep_id)
    if sweep is None:
        raise not_found()
    asset = db.get_one(Asset, sweep.asset_id)
    access = scope_access(db, user, asset.scope_id)
    document = inventory.document_for(db, sweep.id)
    listed, truncated = inventory.components(db, sweep.id, document) if document else ([], False)
    return Inventory(
        sweep_id=sweep.id,
        asset_id=asset.id,
        asset_name=asset.name,
        hub_id=access.hub.id,
        scope_id=access.scope.id,
        scope_name=access.scope.name,
        version=sweep.version,
        commit=sweep.commit_sha,
        created_at=sweep.created_at,
        available=document is not None,
        truncated=truncated,
        components=listed,
    )


@router.get("/hubs/{hub_id}/sweeps")
def list_hub_sweeps(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[SweepSummary]:
    return sweeps.hub_sweeps(db, user.id, hub_access(db, user, hub_id))


@router.get("/hubs/{hub_id}/findings")
def list_hub_findings(
    hub_id: uuid.UUID,
    user: CurrentUser,
    db: Database,
    status: FindingStatus | None = None,
    severity: Severity | None = None,
    category: Literal["secrets", "deps", "code"] | None = None,
    asset_id: uuid.UUID | None = None,
) -> list[FindingSummary]:
    access = hub_access(db, user, hub_id)
    return sweeps.hub_findings(db, user.id, access, status, severity, category, asset_id)


@router.get("/hubs/{hub_id}/finding-assets")
def list_finding_assets(hub_id: uuid.UUID, user: CurrentUser, db: Database) -> list[AssetOption]:
    return sweeps.finding_assets(db, user.id, hub_access(db, user, hub_id))
