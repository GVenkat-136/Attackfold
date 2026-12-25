"""Adding Assets by category, and the targets and components inside them."""

import secrets
import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.permissions import ScopeAccess
from app.schemas.assets import AssetProfile, NewAsset, TargetFields, TargetRequest
from app.schemas.targets import clean_scan_types, clean_target
from app.services.assets import (
    LimitReached,
    check_asset_limit,
    is_duplicate,
    lock,
    reset_proof,
    save,
    verify_secrets,
)
from app.services.audit import record
from app.services.plans import effective_plan
from shared.capabilities import KIND_OF_CATEGORY, KIND_OF_TYPE, TARGET_TYPES
from shared.db import Asset, Component, Hub, Plan, Sweep, Target, TargetType
from shared.sweeps import valid_version


class Refused(Exception):
    """The request clashes with what the Asset already holds."""


def _check_target_limit(db: Session, hub_id: uuid.UUID, wanted: int) -> None:
    hub = db.get_one(Hub, hub_id)
    plan_name = db.scalars(select(Plan.name).where(Plan.id == hub.plan_id)).one()
    name, _ = effective_plan(plan_name, hub.trial_ends_at)
    limit = db.scalars(select(Plan.limits).where(Plan.name == name)).one().get("targets_per_asset")
    if limit is not None and wanted > limit:
        raise LimitReached(f"Your {name.title()} plan allows {limit} targets in an Asset.")


def _component(db: Session, asset_id: uuid.UUID, name: str) -> uuid.UUID | None:
    """The component of that name, made if it is new."""
    name = name.strip()
    if not name:
        return None
    query = select(Component).where(Component.asset_id == asset_id, Component.name == name)
    found = db.scalar(query)
    if found is None:
        found = Component(asset_id=asset_id, name=name)
        db.add(found)
        db.flush()
    return found.id


def _drop_unused_components(db: Session, asset_id: uuid.UUID) -> None:
    used = select(Target.component_id).where(
        Target.asset_id == asset_id, Target.component_id.is_not(None)
    )
    db.execute(delete(Component).where(Component.asset_id == asset_id, Component.id.not_in(used)))


def _apply(db: Session, asset: Asset, target: Target, body: TargetFields) -> None:
    """Checks the values and puts them on the target."""
    kind = KIND_OF_TYPE[target.type]
    address, platform = clean_target(kind, body.address, body.platform)
    branch = None
    if target.type is TargetType.REPOSITORY:
        branch = (body.branch or "").strip() or None
    if branch and not valid_version(branch):
        raise ValueError("That is not a branch name.")
    if is_duplicate(asset, target, target.type, address, platform, branch):
        raise Refused("This Asset already has that target.")
    if target.address is not None and address != target.address:
        reset_proof(target)
    target.address, target.platform, target.branch = address, platform, branch
    target.scan_types = clean_scan_types(kind, body.scan_types)
    target.verify_secrets = verify_secrets(body.verify_secrets, target.scan_types)
    target.environment = body.environment
    # A repository is not reachable in the way a running system is.
    if target.type is not TargetType.REPOSITORY:
        target.exposure = body.exposure
    target.component_id = _component(db, asset.id, body.component)


def _new_target(db: Session, asset: Asset, body: TargetRequest) -> Target:
    if body.type not in TARGET_TYPES[asset.category]:
        raise ValueError("This category of Asset cannot hold that kind of target.")
    taken = any(target.id == asset.id for target in asset.targets)
    target = Target(
        id=uuid.uuid4() if taken else asset.id,
        type=body.type,
        verification_token=secrets.token_urlsafe(32),
    )
    _apply(db, asset, target, body)
    asset.targets.append(target)
    return target


def _detail(asset: Asset, target: Target) -> dict[str, str]:
    return {
        "scope_id": str(asset.scope_id),
        "target": target.address,
        "branch": target.branch or "",
        "verify_secrets": str(target.verify_secrets),
    }


def create(db: Session, user_id: uuid.UUID, access: ScopeAccess, body: NewAsset) -> Asset:
    """Stores what was described. Nothing is scanned or checked."""
    check_asset_limit(db, access.hub.id)
    _check_target_limit(db, access.hub.id, len(body.targets))
    asset = Asset(
        id=uuid.uuid4(),
        scope_id=access.scope.id,
        name=body.name,
        kind=KIND_OF_CATEGORY[body.category],
        category=body.category,
        description=body.description.strip(),
        targets=[],
    )
    db.add(asset)
    save(db)
    for wanted in body.targets:
        target = _new_target(db, asset, wanted)
        if target.id == asset.id:
            asset.kind = KIND_OF_TYPE[target.type]
    save(db)
    primary = asset.primary
    detail = {"scope_id": str(asset.scope_id), "target": primary.address if primary else ""}
    record(db, user_id, "asset.created", "asset", asset.id, detail)
    # Each target too, so live secret checks turned on here are on record.
    for target in asset.targets:
        record(db, user_id, "asset.target_added", "asset", asset.id, _detail(asset, target))
    db.commit()
    return asset


def edit_profile(db: Session, user_id: uuid.UUID, asset: Asset, body: AssetProfile) -> None:
    lock(db, asset)
    if any(target.type not in TARGET_TYPES[body.category] for target in asset.targets):
        raise Refused("This Asset has a target that the new category cannot hold.")
    changed = body.category is not asset.category
    asset.name, asset.category = body.name, body.category
    asset.description = body.description.strip()
    if changed and not asset.targets:
        asset.kind = KIND_OF_CATEGORY[body.category]
    save(db)
    detail = {"scope_id": str(asset.scope_id), "category": asset.category.value}
    record(db, user_id, "asset.updated", "asset", asset.id, detail)
    db.commit()


def add(db: Session, user_id: uuid.UUID, access: ScopeAccess, asset: Asset,
        body: TargetRequest) -> None:  # fmt: skip
    lock(db, asset)
    _check_target_limit(db, access.hub.id, len(asset.targets) + 1)
    target = _new_target(db, asset, body)
    save(db)
    record(db, user_id, "asset.target_added", "asset", asset.id, _detail(asset, target))
    db.commit()


def change(db: Session, user_id: uuid.UUID, asset: Asset, target: Target,
           body: TargetFields) -> None:  # fmt: skip
    lock(db, asset)
    old_address = target.address
    _apply(db, asset, target, body)
    db.flush()
    _drop_unused_components(db, asset.id)
    detail = {**_detail(asset, target), "old_target": old_address}
    record(db, user_id, "asset.target_updated", "asset", asset.id, detail)
    db.commit()


def remove(db: Session, user_id: uuid.UUID, asset: Asset, target: Target) -> None:
    lock(db, asset)
    # Scan history is kept, so a target that has been scanned stays.
    if db.scalar(select(Sweep.id).where(Sweep.target_id == target.id).limit(1)):
        db.rollback()
        raise Refused(
            "This target has Sweeps, so it cannot be removed. Delete the Asset to remove everything."
        )
    record(db, user_id, "asset.target_removed", "asset", asset.id, _detail(asset, target))
    asset.targets.remove(target)
    db.delete(target)
    db.flush()
    _drop_unused_components(db, asset.id)
    db.commit()
