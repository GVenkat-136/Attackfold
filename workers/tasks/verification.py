import uuid
from datetime import UTC, datetime

from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy.orm import Session

from shared.db import Asset, AuditLog, Scope, Target, VerificationMethod, VerificationStatus
from shared.verification import TASK_NAME, host_of
from workers.app import app
from workers.database import get_engine
from workers.ownership.check import check_ownership

TOOK_TOO_LONG = "The check took too long. Try again."


def _is_current(target: Target, address: str, requested_at: datetime) -> bool:
    """Only the newest check of an unchanged address may write a result."""
    return (
        target.address == address
        and target.check_requested_at == requested_at
        and target.verification_status is VerificationStatus.CHECKING
    )


def run_verification(
    db: Session,
    target_id: uuid.UUID,
    actor_id: uuid.UUID,
    method: VerificationMethod,
    address: str,
    requested_at: datetime,
) -> None:
    target = db.get(Target, target_id)
    if target is None or not _is_current(target, address, requested_at):
        return
    token = target.verification_token
    asset_id = target.asset_id
    db.rollback()  # Hold no transaction open while waiting on the network.
    try:
        problem = check_ownership(method, host_of(address), token)
    except SoftTimeLimitExceeded:
        problem = TOOK_TOO_LONG
    # The Asset first, then its target: the API takes them in the same order.
    asset = db.get(Asset, asset_id, with_for_update=True)
    target = db.get(Target, target_id, with_for_update=True, populate_existing=True)
    if asset is None or target is None:
        return
    if not _is_current(target, address, requested_at) or target.verification_token != token:
        return
    target.verification_message = problem
    if problem is None:
        target.verification_status = VerificationStatus.VERIFIED
        target.verified_at = datetime.now(UTC)
        target.verified_target = address
        scope = db.get_one(Scope, asset.scope_id)
        db.add(
            AuditLog(
                hub_id=scope.hub_id,
                scope_id=scope.id,
                actor_id=actor_id,
                action="asset.verified",
                target_type="asset",
                target_id=asset.id,
                detail={"method": method.value, "target": address, "name": asset.name},
            )
        )
    else:
        target.verification_status = VerificationStatus.FAILED
        target.verified_at = None
        target.verified_target = None
    db.commit()


@app.task(  # type: ignore[untyped-decorator]
    name=TASK_NAME, soft_time_limit=15, time_limit=20, ignore_result=True
)
def verify_asset(
    target_id: str, actor_id: str, method: str, target: str, requested_at: str
) -> None:
    with Session(get_engine()) as db:
        run_verification(
            db,
            uuid.UUID(target_id),
            uuid.UUID(actor_id),
            VerificationMethod(method),
            target,
            datetime.fromisoformat(requested_at),
        )
