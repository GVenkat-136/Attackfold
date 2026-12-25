import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import case, func, or_, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from app.core.permissions import HubAccess
from app.schemas.overview import ActivityEntry, HubAsset, OpenCounts
from app.services.sweeps import visible_scope_ids
from shared.db import Asset, AuditLog, Finding, FindingEvent, Role, Scope, Sweep, Target, User
from shared.sweeps import sweep_state

LIMIT = 100

# {name} is the Asset, Scope or person the entry is about.
MESSAGES = {
    "hub.created": "Created the Hub",
    "hub.renamed": "Renamed the Hub",
    "scope.created": "Created the Scope {name}",
    "scope.updated": "Updated the details of the Scope {name}",
    "scope.renamed": "Renamed a Scope to {name}",
    "scope.deleted": "Deleted the Scope {name}",
    "scope.member_added": "Added {name} to a Scope",
    "scope.member_removed": "Removed {name} from a Scope",
    "scope.member_role_changed": "Changed the Scope role of {name}",
    "asset.created": "Added the Asset {name}",
    "asset.updated": "Updated the Asset {name}",
    "asset.deleted": "Deleted the Asset {name}",
    "asset.target_added": "Added a target to {name}",
    "asset.target_updated": "Changed a target of {name}",
    "asset.target_removed": "Removed a target from {name}",
    "asset.verification_requested": "Asked to verify ownership of {name}",
    "sweep.requested": "Ran a Sweep of {name}",
    "github.connected": "Connected the GitHub account {account}",
    "github.disconnected": "Disconnected the GitHub account {account}",
}
STATUS_WORDS = {
    "open": "Open", "fixed": "Fixed", "accepted_risk": "Accepted Risk", "dismissed": "Dismissed"
}  # fmt: skip


def hub_assets(db: Session, user_id: uuid.UUID, access: HubAccess) -> list[HubAsset]:
    rows = db.execute(
        select(Asset, Scope.name)
        .join(Scope, Scope.id == Asset.scope_id)
        .where(Asset.scope_id.in_(visible_scope_ids(db, user_id, access)))
        .order_by(Scope.name, Asset.name)
    ).all()
    ids = [asset.id for asset, _ in rows]
    latest = {
        sweep.asset_id: sweep
        for sweep in db.scalars(
            select(Sweep)
            .join(Asset, Asset.id == Sweep.asset_id)
            .join(Target, Target.id == Sweep.target_id)
            # A Sweep of an old address says nothing about the current one.
            .where(Sweep.asset_id.in_(ids), Sweep.target == Target.address)
            .ext(distinct_on(Sweep.asset_id))
            .order_by(Sweep.asset_id, Sweep.created_at.desc())
        )
    }
    counts: dict[uuid.UUID, dict[str, int]] = {}
    for asset_id, severity, number in db.execute(
        select(Finding.asset_id, Finding.severity, func.count())
        .join(Asset, Asset.id == Finding.asset_id)
        .join(Target, Target.id == Finding.target_id)
        .where(Asset.id.in_(ids), Finding.target == Target.address, Finding.status == "open")
        .group_by(Finding.asset_id, Finding.severity)
    ):
        counts.setdefault(asset_id, {})[severity] = number
    now = datetime.now(UTC)
    result = []
    for asset, scope_name in rows:
        sweep = latest.get(asset.id)
        result.append(
            HubAsset(
                id=asset.id,
                name=asset.name,
                kind=asset.kind,
                category=asset.category,
                environment=asset.primary.environment if asset.primary else None,
                exposure=asset.primary.exposure if asset.primary else None,
                scope_id=asset.scope_id,
                scope_name=scope_name,
                last_sweep_id=sweep.id if sweep else None,
                last_sweep_status=sweep_state(sweep, now) if sweep else None,
                last_sweep_at=sweep.created_at if sweep else None,
                open_findings=OpenCounts(**counts.get(asset.id, {})),
            )
        )
    return result


def _link(entry: AuditLog, existing: set[uuid.UUID]) -> str | None:
    if entry.target_type == "sweep" and entry.target_id in existing:
        return f"/sweeps/{entry.target_id}"
    if entry.target_type == "asset" and entry.target_id in existing:
        return f"/assets/{entry.target_id}"
    # Nothing to open once the Scope is gone.
    if entry.scope_id in existing and entry.target_type != "sweep":
        return f"/scopes/{entry.scope_id}"
    return None


def _status_changes(db: Session, access: HubAccess, scope_ids: Any) -> list[Any]:
    """Changes made together read as one line, not one for each finding."""
    # One person's change shares a time. A Sweep reopens one by one, so by minute and Asset.
    system = FindingEvent.user_id.is_(None)
    when = case((system, func.date_trunc("minute", FindingEvent.created_at)),
                else_=FindingEvent.created_at)  # fmt: skip
    of_asset = case((system, Asset.id), else_=None)
    rows = db.execute(
        select(
            func.max(FindingEvent.created_at).label("created_at"),
            User.name,
            FindingEvent.to_status,
            func.count().label("number"),
            func.min(Asset.name).label("asset_name"),
            func.count(func.distinct(Asset.id)).label("assets"),
        )
        .join(Finding, Finding.id == FindingEvent.finding_id)
        .join(Asset, Asset.id == Finding.asset_id)
        .join(Scope, Scope.id == Asset.scope_id)
        .outerjoin(User, User.id == FindingEvent.user_id)
        .where(Scope.hub_id == access.hub.id, Scope.id.in_(scope_ids))
        .group_by(when, of_asset, User.name, FindingEvent.to_status)
        .order_by(func.max(FindingEvent.created_at).desc())
        .limit(LIMIT)
    )
    return list(rows)


def activity(db: Session, user_id: uuid.UUID, access: HubAccess) -> list[ActivityEntry]:
    """A Hub Owner sees the whole Hub. Others see only what happened in their Scopes."""
    scope_ids = visible_scope_ids(db, user_id, access)
    query = (
        select(AuditLog, User.name)
        .outerjoin(User, User.id == AuditLog.actor_id)
        .where(AuditLog.hub_id == access.hub.id, AuditLog.action.in_(MESSAGES))
        # Creating a Scope adds its creator, which is already said by "Created the Scope".
        .where(
            or_(AuditLog.action != "scope.member_added", AuditLog.target_id != AuditLog.actor_id)
        )
    )
    if access.role is not Role.OWNER:
        query = query.where(AuditLog.scope_id.in_(scope_ids))
    rows = db.execute(query.order_by(AuditLog.created_at.desc()).limit(LIMIT)).all()
    ids = [entry.target_id for entry, _ in rows]
    places = [entry.scope_id for entry, _ in rows if entry.scope_id]
    existing = (
        set(db.scalars(select(Asset.id).where(Asset.id.in_(ids))))
        | set(db.scalars(select(Sweep.id).where(Sweep.id.in_(ids))))
        | set(db.scalars(select(Scope.id).where(Scope.id.in_(places))))
    )
    entries = []
    for entry, actor in rows:
        detail = entry.detail or {}
        words = {"name": detail.get("name", "(removed)"), "account": detail.get("account", "")}
        message = MESSAGES[entry.action].format(**words)
        if entry.action == "scope.renamed" and "name" not in detail:
            message = "Renamed a Scope"
        entries.append(
            ActivityEntry(
                at=entry.created_at,
                actor=actor or "Someone",
                message=message,
                link=_link(entry, existing),
            )
        )
    for row in _status_changes(db, access, scope_ids):
        what = "1 finding" if row.number == 1 else f"{row.number} findings"
        where = f" in {row.asset_name}" if row.assets == 1 else ""
        entries.append(
            ActivityEntry(
                at=row.created_at,
                actor=row.name or "Attackfold",
                message=f"Marked {what}{where} as {STATUS_WORDS[row.to_status]}",
                link=None,
            )
        )
    entries.sort(key=lambda item: item.at, reverse=True)
    return entries[:LIMIT]
