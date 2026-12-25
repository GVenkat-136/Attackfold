import uuid

from sqlalchemy.orm import Session

from shared.db import Asset, AuditLog, Scope, Sweep, User


def _place(
    db: Session, target_type: str, target_id: uuid.UUID, detail: dict[str, str]
) -> tuple[uuid.UUID | None, uuid.UUID | None, str | None]:
    """The Hub and Scope an entry belongs to, and the name of what it is about."""
    if target_type == "hub":
        return target_id, None, None
    name = None
    scope_id = None
    if target_type == "sweep" and (sweep := db.get(Sweep, target_id)):
        target_type, target_id = "asset", sweep.asset_id
    if target_type == "asset" and (asset := db.get(Asset, target_id)):
        scope_id, name = asset.scope_id, asset.name
    elif target_type == "scope":
        scope_id = target_id
    elif target_type == "user":
        person = db.get(User, target_id)
        name = person.name if person else None
        if "hub_id" in detail:
            return uuid.UUID(detail["hub_id"]), None, name
        scope_id = uuid.UUID(detail["scope_id"]) if "scope_id" in detail else None
    scope = db.get(Scope, scope_id) if scope_id else None
    if target_type == "scope" and scope:
        name = scope.name
    return (scope.hub_id if scope else None), scope_id, name


def record(
    db: Session,
    actor_id: uuid.UUID,
    action: str,
    target_type: str,
    target_id: uuid.UUID,
    detail: dict[str, str] | None = None,
) -> None:
    """Adds the entry to the caller's transaction, so both are saved or neither."""
    hub_id, scope_id, name = _place(db, target_type, target_id, detail or {})
    if name:
        # Kept as it was then, so the history still reads after a rename or delete.
        detail = {**(detail or {}), "name": name}
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            hub_id=hub_id,
            scope_id=scope_id,
            detail=detail,
        )
    )
