import uuid

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.hub import Role, role_column_type


class Scope(Base):
    __tablename__ = "scopes"
    __table_args__ = (UniqueConstraint("hub_id", "name"),)

    hub_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hubs.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))


class ScopeMember(Base):
    __tablename__ = "scope_members"
    __table_args__ = (UniqueConstraint("scope_id", "user_id"),)

    scope_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scopes.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    role: Mapped[Role] = mapped_column(role_column_type())
