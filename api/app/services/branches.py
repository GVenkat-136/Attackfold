"""Branch names of a repository that is being added, read by a worker."""

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.permissions import ScopeAccess
from app.core.queue import TaskQueue
from app.schemas.branches import Branches
from app.schemas.targets import clean_target
from app.services.audit import record
from app.services.sweeps import CannotSweep, LimitReached, QueueDown
from app.services.versions import LISTINGS_PER_DAY, SECONDS_BETWEEN
from shared.db import AssetKind, AuditLog, BranchLookup, Hub, Scope, User
from shared.sweeps import BRANCHES_TASK_NAME, LISTING_LIFETIME, clone_url

LOOKUPS_AT_ONCE = 2


def _address(url: str) -> str:
    """The same cleaning a target gets, and only hosts a worker may read.

    Written one way, so a trailing ".git" does not make a second lookup.
    """
    address, _ = clean_target(AssetKind.REPOSITORY, url, None)
    fetched = clone_url(address)
    if fetched is None:
        raise CannotSweep("Only GitHub, GitLab and Bitbucket repositories can be read.")
    return fetched.removesuffix(".git")


def _find(db: Session, scope_id: uuid.UUID, address: str) -> BranchLookup | None:
    query = select(BranchLookup).where(
        BranchLookup.scope_id == scope_id, BranchLookup.url == address
    )
    return db.scalar(query)


def describe(db: Session, scope_id: uuid.UUID, url: str) -> Branches:
    lookup = _find(db, scope_id, _address(url))
    if lookup is None:
        return Branches(branches=[], listed=False, is_listing=False, error=None)
    waiting = lookup.listed_at is None or lookup.listed_at < lookup.requested_at
    stuck = waiting and datetime.now(UTC) - lookup.requested_at > LISTING_LIFETIME
    return Branches(
        branches=lookup.branches,
        listed=lookup.listed_at is not None,
        is_listing=waiting and not stuck,
        error="We could not read the branches. Try again." if stuck else lookup.error,
    )


def _check_busy(db: Session, hub_id: uuid.UUID, now: datetime) -> None:
    """Each lookup holds a worker that other jobs need, so a Hub gets few at once."""
    waiting = db.scalar(
        select(func.count(BranchLookup.id))
        .join(Scope, Scope.id == BranchLookup.scope_id)
        .where(
            Scope.hub_id == hub_id,
            BranchLookup.requested_at > now - LISTING_LIFETIME,
            (BranchLookup.listed_at.is_(None))
            | (BranchLookup.listed_at < BranchLookup.requested_at),
        )
    )
    if (waiting or 0) >= LOOKUPS_AT_ONCE:
        raise LimitReached("Other branch lists are still loading. Try again in a moment.")


def request(
    db: Session, user_id: uuid.UUID, access: ScopeAccess, url: str, queue: TaskQueue
) -> None:
    address = _address(url)
    # Locking the person keeps their count right when requests arrive together.
    db.scalars(select(User.id).where(User.id == user_id).with_for_update()).one()
    # Locking the Hub too makes requests that arrive together take turns, so the
    # count below holds and one repository is not recorded twice.
    db.get(Hub, access.hub.id, with_for_update={"key_share": True})
    now = datetime.now(UTC)
    lookup = _find(db, access.scope.id, address)
    if lookup and now - lookup.requested_at < timedelta(seconds=SECONDS_BETWEEN):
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
    _check_busy(db, access.hub.id, now)
    if lookup is None:
        lookup = BranchLookup(scope_id=access.scope.id, url=address, requested_at=now)
        db.add(lookup)
    lookup.requested_at, lookup.error = now, None
    record(db, user_id, "versions.requested", "scope", access.scope.id, {"target": address})
    db.commit()
    try:
        queue.send(BRANCHES_TASK_NAME, [str(lookup.id)])
    except Exception as error:
        lookup.listed_at = datetime.now(UTC)
        lookup.error = "We could not read the branches. Try again shortly."
        db.commit()
        raise QueueDown from error
