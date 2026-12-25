import uuid

from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_log"

    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(64))
    target_type: Mapped[str] = mapped_column(String(32))
    target_id: Mapped[uuid.UUID]
    # Where it happened, so a Hub can show its own history. No link to the Scope,
    # so the entry stays after what it mentions is gone.
    hub_id: Mapped[uuid.UUID | None] = mapped_column(index=True)
    scope_id: Mapped[uuid.UUID | None]
    detail: Mapped[dict[str, str] | None] = mapped_column(JSON(none_as_null=True))
