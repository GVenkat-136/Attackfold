"""What can be assessed. One Asset holds one or more targets, grouped by component.

An Asset's first target shares its id, which the API's older fields rely on.
"""

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import JSON, DateTime, ForeignKey, String, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.asset import (
    CHECK_LIFETIME,
    AssetKind,
    VerificationStatus,
    _text_enum,
)
from shared.db.base import Base


class TargetType(StrEnum):
    REPOSITORY = "repository"
    WEB = "web"
    API = "api"
    MOBILE_BUILD = "mobile_build"
    CLOUD_ACCOUNT = "cloud_account"
    NETWORK = "network"
    IMAGE = "image"
    AI_ENDPOINT = "ai_endpoint"


TYPE_OF_KIND = {
    AssetKind.REPOSITORY: TargetType.REPOSITORY,
    AssetKind.WEB_APP: TargetType.WEB,
    AssetKind.API: TargetType.API,
    AssetKind.MOBILE_APP: TargetType.MOBILE_BUILD,
    AssetKind.CLOUD_ACCOUNT: TargetType.CLOUD_ACCOUNT,
    AssetKind.AI_MODEL: TargetType.AI_ENDPOINT,
}


class Component(Base):
    """A part of an Asset, such as its admin portal."""

    __tablename__ = "components"
    __table_args__ = (UniqueConstraint("asset_id", "name"),)

    asset_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("assets.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))


class Target(Base):
    __tablename__ = "targets"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("assets.id", ondelete="CASCADE"), index=True
    )
    component_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("components.id", ondelete="SET NULL"), index=True
    )
    type: Mapped[TargetType] = mapped_column(_text_enum(TargetType, "type"))
    # A URL, a package id or a cloud account id. Never a credential.
    address: Mapped[str] = mapped_column(String(2048))
    platform: Mapped[str | None] = mapped_column(String(16))
    # The branch a repository is scanned on. Empty means its default branch.
    branch: Mapped[str | None] = mapped_column(String(200))
    environment: Mapped[str | None] = mapped_column(String(12))
    exposure: Mapped[str | None] = mapped_column(String(10))
    scan_types: Mapped[list[str]] = mapped_column(JSON)
    # Ask providers whether found secrets work. Off unless someone turns it on.
    verify_secrets: Mapped[bool] = mapped_column(default=False, server_default=false())

    # Proof that the people here control the address.
    verification_token: Mapped[str] = mapped_column(String(64))
    verification_status: Mapped[VerificationStatus] = mapped_column(
        _text_enum(VerificationStatus, "verification_status"),
        default=VerificationStatus.UNVERIFIED,
    )
    verification_message: Mapped[str | None] = mapped_column(String(300))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The exact address that was proven. Verified only counts while it equals address.
    verified_target: Mapped[str | None] = mapped_column(String(2048))
    check_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    check_window_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checks_in_window: Mapped[int] = mapped_column(default=0)

    def proof_state(self, now: datetime) -> VerificationStatus:
        """The status to show and to act on. Anything that would run a test must use this."""
        status = self.verification_status
        if status is VerificationStatus.VERIFIED and self.verified_target != self.address:
            return VerificationStatus.UNVERIFIED
        started = self.check_requested_at
        if status is VerificationStatus.CHECKING and started and now - started > CHECK_LIFETIME:
            return VerificationStatus.FAILED
        return status
