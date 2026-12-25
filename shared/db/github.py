import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Base


class GitHubConnection(Base):
    """A GitHub App installation a Hub may use. No token is stored."""

    __tablename__ = "github_connections"
    __table_args__ = (UniqueConstraint("hub_id", "installation_id"),)

    hub_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hubs.id", ondelete="CASCADE"))
    installation_id: Mapped[int] = mapped_column(BigInteger)
    account: Mapped[str] = mapped_column(String(100))
    connected_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    # Only what the person who connected could open: {"id", "name", "private"}.
    repositories: Mapped[list[dict[str, Any]]] = mapped_column(JSON)


class GitHubState(Base):
    """One trip to GitHub and back. Good once, for one person and one Hub."""

    __tablename__ = "github_states"

    hub_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("hubs.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used: Mapped[bool] = mapped_column(default=False)
    # Filled when the person has several accounts to choose between.
    choices: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON(none_as_null=True))
