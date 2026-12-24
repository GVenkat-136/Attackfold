import uuid
from datetime import UTC, datetime

from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy.orm import Session

from shared.db import Asset, AuditLog, VerificationMethod, VerificationStatus
from shared.verification import TASK_NAME, host_of
from workers.app import app
from workers.database import get_engine
from workers.ownership.check import check_ownership

TOOK_TOO_LONG = "The check took too long. Try again."


def _is_current(asset: Asset | None, target: str, requested_at: datetime) -> bool:
    """Only the newest check of an unchanged target may write a result."""
    return (
        asset is not None
        and asset.target == target
        and asset.check_requested_at == requested_at
        and asset.verification_status is VerificationStatus.CHECKING
    )


def run_verification(
    db: Session,
    asset_id: uuid.UUID,
    actor_id: uuid.UUID,
    method: VerificationMethod,
    target: str,
    requested_at: datetime,
) -> None:
    asset = db.get(Asset, asset_id)
    if asset is None or not _is_current(asset, target, requested_at):
        return
    token = asset.verification_token
    db.rollback()  # Hold no transaction open while waiting on the network.
    try:
        problem = check_ownership(method, host_of(target), token)
    except SoftTimeLimitExceeded:
        problem = TOOK_TOO_LONG
    asset = db.get(Asset, asset_id, with_for_update=True)
    if asset is None or not _is_current(asset, target, requested_at):
        return
    if asset.verification_token != token:
        return
    asset.verification_message = problem
    if problem is None:
        asset.verification_status = VerificationStatus.VERIFIED
        asset.verified_at = datetime.now(UTC)
        asset.verified_target = target
        db.add(
            AuditLog(
                actor_id=actor_id,
                action="asset.verified",
                target_type="asset",
                target_id=asset.id,
                detail={"method": method.value, "target": target},
            )
        )
    else:
        asset.verification_status = VerificationStatus.FAILED
        asset.verified_at = None
        asset.verified_target = None
    db.commit()


@app.task(  # type: ignore[untyped-decorator]
    name=TASK_NAME, soft_time_limit=15, time_limit=20, ignore_result=True
)
def verify_asset(asset_id: str, actor_id: str, method: str, target: str, requested_at: str) -> None:
    with Session(get_engine()) as db:
        run_verification(
            db,
            uuid.UUID(asset_id),
            uuid.UUID(actor_id),
            VerificationMethod(method),
            target,
            datetime.fromisoformat(requested_at),
        )
