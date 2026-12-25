import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import not_found, require, scope_access
from app.schemas.findings import FindingEventView, StatusChange
from shared.db import Asset, Finding, FindingEvent, Target, User

READ_ONLY = "Your role in this Scope is read only."


class Changed(Exception):
    """Someone else changed one of the findings first."""


def change_status(db: Session, user: User, change: StatusChange) -> None:
    """All of them change, or none do."""
    wanted = {item.id: item.revision for item in change.findings}
    # Findings from an Asset's old address are read only, so they are not looked up.
    mine = (Finding.id.in_(wanted), Finding.target == Target.address)
    join = (Target, Target.id == Finding.target_id)
    scope_ids = db.scalars(
        select(Asset.scope_id).join(Finding, Finding.asset_id == Asset.id).join(*join).where(*mine)
    )
    # Permission first, so no one can hold locks on findings that are not theirs.
    for scope_id in set(scope_ids):
        require(scope_access(db, user, scope_id).can_manage_assets, READ_ONLY)
    # Locked in one order, so two people changing many at once cannot deadlock.
    rows = db.scalars(
        select(Finding).join(*join).where(*mine).order_by(Finding.id).with_for_update(of=Finding)
    ).all()
    if len(rows) != len(wanted):
        raise not_found()
    if any(finding.revision != wanted[finding.id] for finding in rows):
        db.rollback()
        raise Changed
    for finding in rows:
        if finding.status == change.status:
            continue
        db.add(
            FindingEvent(
                finding_id=finding.id,
                user_id=user.id,
                from_status=finding.status,
                to_status=change.status,
                reason=change.reason,
            )
        )
        finding.status = change.status
        finding.revision += 1
    db.commit()


def history(db: Session, user: User, finding_id: uuid.UUID) -> list[FindingEventView]:
    scope_id = db.scalar(
        select(Asset.scope_id)
        .join(Finding, Finding.asset_id == Asset.id)
        .where(Finding.id == finding_id)
    )
    if scope_id is None:
        raise not_found()
    scope_access(db, user, scope_id)
    rows = db.execute(
        select(FindingEvent, User.name)
        .outerjoin(User, User.id == FindingEvent.user_id)
        .where(FindingEvent.finding_id == finding_id)
        .order_by(FindingEvent.created_at.desc())
        .limit(100)
    )
    return [
        FindingEventView(
            at=event.created_at,
            by=name or "Attackfold",
            from_status=event.from_status,
            to_status=event.to_status,
            reason=event.reason,
        )
        for event, name in rows
    ]
