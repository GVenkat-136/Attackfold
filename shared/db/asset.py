import uuid
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column

from shared.db.base import Base

# A check that has not answered by now never will.
CHECK_LIFETIME = timedelta(minutes=3)


class AssetKind(StrEnum):
    REPOSITORY = "repository"
    WEB_APP = "web_app"
    API = "api"
    MOBILE_APP = "mobile_app"
    CLOUD_ACCOUNT = "cloud_account"
    AI_MODEL = "ai_model"


class Category(StrEnum):
    WEB_APPLICATION = "web_application"
    API = "api"
    MOBILE_APPLICATION = "mobile_application"
    INFRASTRUCTURE = "infrastructure"
    AI_APPLICATION = "ai_application"
    CODE_PROJECT = "code_project"


CATEGORY_OF_KIND = {
    AssetKind.REPOSITORY: Category.CODE_PROJECT,
    AssetKind.WEB_APP: Category.WEB_APPLICATION,
    AssetKind.API: Category.API,
    AssetKind.MOBILE_APP: Category.MOBILE_APPLICATION,
    AssetKind.CLOUD_ACCOUNT: Category.INFRASTRUCTURE,
    AssetKind.AI_MODEL: Category.AI_APPLICATION,
}


class Environment(StrEnum):
    PRODUCTION = "production"
    STAGING = "staging"
    TESTING = "testing"
    DEVELOPMENT = "development"


class Exposure(StrEnum):
    INTERNET = "internet"
    INTERNAL = "internal"


class ScanType(StrEnum):
    SECRETS = "secrets"
    DEPENDENCIES = "dependencies"
    CODE = "code"
    CONTAINERS_SBOM = "containers_sbom"
    DYNAMIC = "dynamic"
    MOBILE_ANALYSIS = "mobile_analysis"
    INFRASTRUCTURE = "infrastructure"
    RED_TEAMING = "red_teaming"


class VerificationStatus(StrEnum):
    UNVERIFIED = "unverified"
    CHECKING = "checking"
    VERIFIED = "verified"
    FAILED = "failed"


class VerificationMethod(StrEnum):
    DNS = "dns"
    FILE = "file"


def _text_enum(enum: type[StrEnum], name: str) -> Enum:
    return Enum(
        enum,
        native_enum=False,
        length=20,
        create_constraint=True,
        name=name,
        values_callable=lambda items: [item.value for item in items],
    )


def _category_of_new_asset(context: Any) -> Category:
    return CATEGORY_OF_KIND[context.get_current_parameters()["kind"]]


class Asset(Base):
    __tablename__ = "assets"
    __table_args__ = (UniqueConstraint("scope_id", "name"),)

    scope_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scopes.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    kind: Mapped[AssetKind] = mapped_column(_text_enum(AssetKind, "kind"))
    category: Mapped[Category] = mapped_column(
        _text_enum(Category, "category"), default=_category_of_new_asset
    )
    # A URL, a package id or a cloud account id, depending on the kind. Never a credential.
    target: Mapped[str] = mapped_column(String(2048))
    # "ios" or "android" for mobile apps, the cloud provider for cloud accounts.
    platform: Mapped[str | None] = mapped_column(String(16))
    # Not set for repositories, where branches and tags already tell versions apart.
    environment: Mapped[str | None] = mapped_column(String(12))
    exposure: Mapped[str | None] = mapped_column(String(10))
    scan_types: Mapped[list[str]] = mapped_column(JSON)
    # Ask providers whether found secrets work. Off unless someone turns it on.
    verify_secrets: Mapped[bool] = mapped_column(default=False, server_default=false())

    verification_token: Mapped[str] = mapped_column(String(64))
    verification_status: Mapped[VerificationStatus] = mapped_column(
        _text_enum(VerificationStatus, "verification_status"),
        default=VerificationStatus.UNVERIFIED,
    )
    verification_message: Mapped[str | None] = mapped_column(String(300))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # The exact target that was proven. Verified only counts while it equals target.
    verified_target: Mapped[str | None] = mapped_column(String(2048))
    check_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    check_window_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checks_in_window: Mapped[int] = mapped_column(default=0)

    def proof_state(self, now: datetime) -> VerificationStatus:
        """The status to show and to act on. Anything that would run a test must use this."""
        status = self.verification_status
        if status is VerificationStatus.VERIFIED and self.verified_target != self.target:
            return VerificationStatus.UNVERIFIED
        started = self.check_requested_at
        if status is VerificationStatus.CHECKING and started and now - started > CHECK_LIFETIME:
            return VerificationStatus.FAILED
        return status
