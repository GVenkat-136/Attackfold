"""What can be assessed. One Asset holds one or more targets, grouped by component.

While Assets still carry their own address, each has a primary target with the
same id, kept in step here. Nothing reads it for a decision yet.
"""

import uuid
from enum import StrEnum
from typing import Any

from sqlalchemy import Connection, ForeignKey, String, UniqueConstraint, event, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, Mapper, mapped_column

from shared.db.asset import Asset, AssetKind, _text_enum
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
    environment: Mapped[str | None] = mapped_column(String(12))
    exposure: Mapped[str | None] = mapped_column(String(10))


def _keep_primary_target(_: Mapper[Any], connection: Connection, asset: Asset) -> None:
    values = {
        "type": TYPE_OF_KIND[AssetKind(asset.kind)],
        "address": asset.target,
        "platform": asset.platform,
        "environment": asset.environment,
        "exposure": asset.exposure,
    }
    statement = insert(Target).values(id=asset.id, asset_id=asset.id, **values)
    changes = {**values, "updated_at": func.now()}
    connection.execute(statement.on_conflict_do_update(index_elements=["id"], set_=changes))


event.listen(Asset, "after_insert", _keep_primary_target)
event.listen(Asset, "after_update", _keep_primary_target)
