import uuid

from sqlalchemy.orm import Session

from app.models import AuditLog


def record(
    db: Session,
    actor_id: uuid.UUID,
    action: str,
    target_type: str,
    target_id: uuid.UUID,
    detail: dict[str, str] | None = None,
) -> None:
    """Adds the entry to the caller's transaction, so both are saved or neither."""
    db.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )
    )
