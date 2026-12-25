import uuid
from datetime import timedelta
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db.base import Base
from shared.db.legacy import LegacyAssetColumns

if TYPE_CHECKING:
    from shared.db.target import Target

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


class Asset(LegacyAssetColumns, Base):
    """One system. Where it is and how it is assessed belongs to its targets."""

    __tablename__ = "assets"
    __table_args__ = (UniqueConstraint("scope_id", "name"),)

    scope_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scopes.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    kind: Mapped[AssetKind] = mapped_column(_text_enum(AssetKind, "kind"))
    category: Mapped[Category] = mapped_column(
        _text_enum(Category, "category"), default=_category_of_new_asset
    )
    description: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    # The database removes them with the Asset.
    targets: Mapped[list["Target"]] = relationship(
        order_by="Target.created_at, Target.id",
        lazy="selectin",
        passive_deletes="all",
    )

    @property
    def primary(self) -> "Target | None":
        """The target the single-target API fields describe: the first one the Asset had."""
        own = next((target for target in self.targets if target.id == self.id), None)
        return own or (self.targets[0] if self.targets else None)
