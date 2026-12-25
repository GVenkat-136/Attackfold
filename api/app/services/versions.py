import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.queue import TaskQueue
from app.schemas.sweeps import Versions
from app.services.audit import record
from app.services.sweeps import LimitReached, QueueDown, check_scannable
from shared.db import Asset, AuditLog, Target, User, VersionList
from shared.sweeps import LISTING_LIFETIME, VERSIONS_TASK_NAME

SECONDS_BETWEEN = 30
LISTINGS_PER_DAY = 100


def describe(db: Session, target: Target) -> Versions:
    listing = db.scalar(select(VersionList).where(VersionList.target_id == target.id))
    if listing is None or listing.target != target.address:
        return Versions(branches=[], tags=[], listed_at=None, is_listing=False, error=None)
    waiting = listing.listed_at is None or listing.listed_at < listing.requested_at
    stuck = waiting and datetime.now(UTC) - listing.requested_at > LISTING_LIFETIME
    return Versions(
        branches=listing.branches,
        tags=listing.tags,
        listed_at=listing.listed_at,
        is_listing=waiting and not stuck,
        error="We could not read the branches and tags. Try again." if stuck else listing.error,
    )


def request(
    db: Session, user_id: uuid.UUID, asset: Asset, target: Target, queue: TaskQueue
) -> None:
    """Asks a worker to read the branch and tag names from the repository host."""
    check_scannable(target)
    # The Asset lock stops two requests from both starting one.
    db.get(Asset, asset.id, with_for_update=True)
    db.refresh(target)  # The address may have changed since it was loaded.
    # The same lock the branch lookup takes, so the shared daily count holds.
    db.scalars(select(User.id).where(User.id == user_id).with_for_update()).one()
    now = datetime.now(UTC)
    listing = db.scalar(select(VersionList).where(VersionList.target_id == target.id))
    if listing and now - listing.requested_at < timedelta(seconds=SECONDS_BETWEEN):
        raise LimitReached("Wait a moment before loading the list again.")
    today = db.scalar(
        select(func.count(AuditLog.id)).where(
            AuditLog.actor_id == user_id,
            AuditLog.action == "versions.requested",
            AuditLog.created_at > now - timedelta(days=1),
        )
    )
    if (today or 0) >= LISTINGS_PER_DAY:
        raise LimitReached("You have loaded this list too many times today.")
    if listing is None:
        listing = VersionList(
            asset_id=asset.id, target_id=target.id, target=target.address, requested_at=now
        )
        db.add(listing)
    if listing.target != target.address:
        listing.branches, listing.tags = [], []
    listing.target, listing.requested_at, listing.error = target.address, now, None
    record(db, user_id, "versions.requested", "asset", asset.id, {"target": target.address})
    db.commit()
    try:
        queue.send(VERSIONS_TASK_NAME, [str(target.id)])
    except Exception as error:
        listing.listed_at = datetime.now(UTC)
        listing.error = "We could not read the branches and tags. Try again shortly."
        db.commit()
        raise QueueDown from error
