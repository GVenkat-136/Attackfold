import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.permissions import ScopeAccess
from app.core.queue import TaskQueue
from app.schemas.assets import (
    AssetCreate,
    AssetDetail,
    AssetSummary,
    AssetUpdate,
    Proof,
    TargetDetail,
)
from app.schemas.targets import clean_scan_types, clean_target
from app.services.audit import record
from app.services.plans import effective_plan
from shared.capabilities import KIND_OF_TYPE
from shared.db import (
    TYPE_OF_KIND,
    Asset,
    AuditLog,
    Component,
    Hub,
    Plan,
    ScanType,
    Scope,
    Sweep,
    Target,
    TargetType,
    User,
    VerificationMethod,
    VerificationStatus,
)
from shared.sweeps import is_active
from shared.verification import (
    NEEDS_PROOF,
    TASK_NAME,
    dns_record_name,
    file_url,
    host_of,
    proof_value,
)

SECONDS_BETWEEN_CHECKS = 30
CHECKS_PER_DAY = 20
CHECKS_PER_USER_PER_DAY = 50
CHECKS_PER_HOST_PER_DAY = 60


class NameTaken(Exception):
    pass


class LimitReached(Exception):
    pass


class TooManyChecks(Exception):
    pass


class NoProofNeeded(Exception):
    pass


class QueueDown(Exception):
    pass


def _status(target: Target) -> VerificationStatus | None:
    return target.proof_state(datetime.now(UTC)) if target.type in NEEDS_PROOF else None


def _message(target: Target) -> str | None:
    state = target.proof_state(datetime.now(UTC))
    if state is not VerificationStatus.FAILED:
        return None
    return target.verification_message or "The check did not finish. Try again."


def lock(db: Session, asset: Asset) -> None:
    """Reads the rows again and holds them, so a change and a check result cannot interleave."""
    # The Asset first, then its target: the worker takes them in the same order.
    db.refresh(asset, with_for_update=True)
    for target in asset.targets:
        db.refresh(target, with_for_update=True)


def _limit_checks(db: Session, user_id: uuid.UUID, host: str, now: datetime) -> None:
    """Counted from the audit log, which outlives a deleted Asset."""
    db.scalars(select(User.id).where(User.id == user_id).with_for_update()).one()
    recent = select(func.count(AuditLog.id)).where(
        AuditLog.action == "asset.verification_requested",
        AuditLog.created_at > now - timedelta(days=1),
    )
    by_user = db.scalar(recent.where(AuditLog.actor_id == user_id)) or 0
    for_host = db.scalar(recent.where(AuditLog.detail["host"].as_string() == host)) or 0
    if by_user >= CHECKS_PER_USER_PER_DAY or for_host >= CHECKS_PER_HOST_PER_DAY:
        raise TooManyChecks("There have been too many checks today. Try again tomorrow.")


def _proof(target: Target) -> Proof | None:
    if target.type not in NEEDS_PROOF:
        return None
    host = host_of(target.address)
    return Proof(
        status=target.proof_state(datetime.now(UTC)),
        message=_message(target),
        verified_at=target.verified_at,
        dns_record_name=dns_record_name(host),
        file_url=file_url(host),
        value=proof_value(target.verification_token),
    )


def summarise(asset: Asset) -> AssetSummary:
    target = asset.primary
    return AssetSummary(
        id=asset.id,
        name=asset.name,
        kind=asset.kind,
        target=target.address if target else "",
        verification_status=_status(target) if target else None,
        environment=target.environment if target else None,
        exposure=target.exposure if target else None,
        category=asset.category,
        target_count=len(asset.targets),
    )


def _place(target: Target, body: AssetUpdate) -> None:
    """Where it runs. A change that does not mention it leaves it alone."""
    if "environment" in body.model_fields_set:
        target.environment = body.environment
    # A repository is not reachable in the way a running system is.
    if "exposure" in body.model_fields_set and target.type is not TargetType.REPOSITORY:
        target.exposure = body.exposure


def _describe_target(target: Target, components: dict[uuid.UUID, str]) -> TargetDetail:
    return TargetDetail(
        id=target.id,
        type=target.type,
        address=target.address,
        platform=target.platform,
        branch=target.branch,
        environment=target.environment,
        exposure=target.exposure,
        scan_types=[ScanType(item) for item in target.scan_types],
        verify_secrets=target.verify_secrets,
        component=components.get(target.component_id, "") if target.component_id else "",
        proof=_proof(target),
    )


def describe(db: Session, asset: Asset, access: ScopeAccess) -> AssetDetail:
    target = asset.primary
    query = select(Component.id, Component.name).where(Component.asset_id == asset.id)
    components: dict[uuid.UUID, str] = {key: name for key, name in db.execute(query)}
    return AssetDetail(
        **summarise(asset).model_dump(),
        platform=target.platform if target else None,
        scan_types=[ScanType(item) for item in target.scan_types] if target else [],
        verify_secrets=target.verify_secrets if target else False,
        scope_id=access.scope.id,
        scope_name=access.scope.name,
        hub_id=access.hub.id,
        can_manage=access.can_manage_assets,
        proof=_proof(target) if target else None,
        description=asset.description,
        # Source code first, then by address, so the list does not move around.
        targets=[
            _describe_target(item, components)
            for item in sorted(
                asset.targets,
                key=lambda t: (t.type is not TargetType.REPOSITORY, t.type, t.address),
            )
        ],
    )


def list_assets(db: Session, scope_id: uuid.UUID) -> list[AssetSummary]:
    assets = db.scalars(select(Asset).where(Asset.scope_id == scope_id).order_by(Asset.name)).all()
    return [summarise(asset) for asset in assets]


def check_asset_limit(db: Session, hub_id: uuid.UUID) -> None:
    # Locking the Hub stops two requests from both taking the last place.
    hub = db.scalars(select(Hub).where(Hub.id == hub_id).with_for_update()).one()
    plan_name = db.scalars(select(Plan.name).where(Plan.id == hub.plan_id)).one()
    name, _ = effective_plan(plan_name, hub.trial_ends_at)
    limits = db.scalars(select(Plan.limits).where(Plan.name == name)).one()
    limit = limits.get("assets_per_hub")
    used = db.scalar(
        select(func.count(Asset.id))
        .join(Scope, Scope.id == Asset.scope_id)
        .where(Scope.hub_id == hub_id)
    )
    if limit is not None and (used or 0) >= limit:
        message = f"Your {name.title()} plan allows {limit} Assets in a Hub."
        if name == "free":
            pro = db.scalars(select(Plan.limits).where(Plan.name == "pro")).one()
            message += f" Pro allows {pro['assets_per_hub']}."
        raise LimitReached(message)


def save(db: Session) -> None:
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        raise NameTaken from error


def verify_secrets(wanted: bool, scan_types: list[str]) -> bool:
    """Only an Asset that is scanned for secrets can ask for live checks."""
    return wanted and ScanType.SECRETS.value in scan_types


def create_asset(db: Session, user_id: uuid.UUID, access: ScopeAccess, body: AssetCreate) -> Asset:
    address, platform = clean_target(body.kind, body.target, body.platform)
    scan_types = clean_scan_types(body.kind, body.scan_types)
    check_asset_limit(db, access.hub.id)
    asset_id = uuid.uuid4()
    target = Target(
        id=asset_id,
        type=TYPE_OF_KIND[body.kind],
        address=address,
        platform=platform,
        scan_types=scan_types,
        verify_secrets=verify_secrets(body.verify_secrets, scan_types),
        verification_token=secrets.token_urlsafe(32),
    )
    asset = Asset(
        id=asset_id, scope_id=access.scope.id, name=body.name, kind=body.kind, targets=[target]
    )
    _place(target, body)
    db.add(asset)
    save(db)
    detail = {
        "scope_id": str(access.scope.id),
        "target": address,
        "verify_secrets": str(target.verify_secrets),
    }
    record(db, user_id, "asset.created", "asset", asset.id, detail)
    db.commit()
    return asset


def update_asset(db: Session, user_id: uuid.UUID, asset: Asset, body: AssetUpdate) -> None:
    lock(db, asset)
    target = asset.primary
    if target is None:
        raise ValueError("Add a target to this Asset first.")
    kind = KIND_OF_TYPE[target.type]
    address, platform = clean_target(kind, body.target, body.platform)
    old_address = target.address
    branch = target.branch if address == old_address else None
    if is_duplicate(asset, target, target.type, address, platform, branch):
        raise Duplicate
    target.branch = branch
    if address != old_address:
        reset_proof(target)
    target.scan_types = clean_scan_types(kind, body.scan_types)
    target.verify_secrets = verify_secrets(body.verify_secrets, target.scan_types)
    target.address, target.platform = address, platform
    asset.name = body.name
    _place(target, body)
    save(db)
    detail = {
        "scope_id": str(asset.scope_id),
        "old_target": old_address,
        "target": address,
        "verify_secrets": str(target.verify_secrets),
    }
    record(db, user_id, "asset.updated", "asset", asset.id, detail)
    db.commit()


def reset_proof(target: Target) -> None:
    """Proof belongs to one address. A new one must be proven again."""
    target.verification_status = VerificationStatus.UNVERIFIED
    target.verification_token = secrets.token_urlsafe(32)
    target.verification_message = None
    target.verified_at = None
    target.verified_target = None


def is_duplicate(
    asset: Asset,
    target: Target,
    kind: TargetType,
    address: str,
    platform: str | None,
    branch: str | None,
) -> bool:
    """Whether another target of the Asset already is that one."""
    return any(
        other is not target
        and (other.type, other.address, other.platform, other.branch)
        == (kind, address, platform, branch)
        for other in asset.targets
    )


class Duplicate(Exception):
    pass


class SweepRunning(Exception):
    pass


def delete_asset(db: Session, user_id: uuid.UUID, asset: Asset) -> None:
    lock(db, asset)
    # A running scan still counts against its limit, so its Asset cannot go yet.
    now = datetime.now(UTC)
    if db.scalar(select(Sweep.id).where(Sweep.asset_id == asset.id, is_active(now)).limit(1)):
        db.rollback()  # Lets go of the lock straight away.
        raise SweepRunning
    address = asset.primary.address if asset.primary else ""
    detail = {"scope_id": str(asset.scope_id), "target": address}
    record(db, user_id, "asset.deleted", "asset", asset.id, detail)
    db.delete(asset)
    db.commit()


def request_verification(
    db: Session,
    user_id: uuid.UUID,
    asset: Asset,
    target: Target | None,
    method: VerificationMethod,
    queue: TaskQueue,
) -> None:
    if target is None or target.type not in NEEDS_PROOF:
        raise NoProofNeeded
    lock(db, asset)
    now = datetime.now(UTC)
    host = host_of(target.address)
    last = target.check_requested_at
    if last and now - last < timedelta(seconds=SECONDS_BETWEEN_CHECKS):
        raise TooManyChecks("Wait a few seconds before checking again.")
    started = target.check_window_started_at
    if started is None or now - started >= timedelta(days=1):
        target.check_window_started_at, target.checks_in_window = now, 0
    if target.checks_in_window >= CHECKS_PER_DAY:
        raise TooManyChecks("This Asset has been checked many times today. Try again tomorrow.")
    _limit_checks(db, user_id, host, now)
    target.checks_in_window += 1
    target.check_requested_at = now
    target.verification_status = VerificationStatus.CHECKING
    target.verification_message = None
    target.verified_at = None
    target.verified_target = None
    detail = {"method": method.value, "host": host, "target": target.address}
    record(db, user_id, "asset.verification_requested", "asset", asset.id, detail)
    db.commit()
    try:
        args = [str(target.id), str(user_id), method.value, target.address, now.isoformat()]
        queue.send(TASK_NAME, args)
    except Exception as error:
        target.verification_status = VerificationStatus.FAILED
        target.verification_message = "We could not start the check. Try again shortly."
        db.commit()
        raise QueueDown from error
