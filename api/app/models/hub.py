import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Role(enum.StrEnum):
    OWNER = "owner"
    OPERATOR = "operator"
    AUDITOR = "auditor"


def role_column_type() -> Enum:
    """A role stored as text, limited by a check constraint."""
    return Enum(
        Role,
        native_enum=False,
        length=16,
        create_constraint=True,
        name="role",
        values_callable=lambda roles: [role.value for role in roles],
    )


class Plan(Base):
    __tablename__ = "plans"

    name: Mapped[str] = mapped_column(String(32), unique=True)
    limits: Mapped[dict[str, Any]] = mapped_column(JSON)


class Hub(Base):
    __tablename__ = "hubs"

    name: Mapped[str] = mapped_column(String(200))
    plan_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("plans.id"))
    trial_ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class HubMember(Base):
    __tablename__ = "hub_members"
    __table_args__ = (UniqueConstraint("hub_id", "user_id"),)

    hub_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hubs.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[Role] = mapped_column(role_column_type())
    is_billing_owner: Mapped[bool] = mapped_column(default=False)
