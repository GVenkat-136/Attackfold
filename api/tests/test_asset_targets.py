"""Migration 0014 keeps what was there, and new Assets get their primary target."""

import uuid
from datetime import UTC, datetime

import pytest
from alembic import command
from sqlalchemy import Engine, delete, func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from conftest import alembic_config
from shared.db import (
    Asset,
    AssetKind,
    Base,
    Category,
    Finding,
    Plan,
    Sweep,
    Target,
    TargetType,
    VerificationStatus,
)
from test_assets import FakeQueue, call, queue, world  # noqa: F401 - the fixtures
from test_hubs_and_scopes import SCOPES, World
from test_sweeps import add_asset, start

KINDS = {
    "repository": ("code_project", "repository"),
    "web_app": ("web_application", "web"),
    "cloud_account": ("infrastructure", "cloud_account"),
}


def test_a_new_asset_has_a_category_and_a_primary_target(world: World) -> None:  # noqa: F811
    asset_id = uuid.UUID(add_asset(world))
    asset = world.db.get_one(Asset, asset_id)
    target = world.db.get_one(Target, asset_id)
    assert asset.category is Category.CODE_PROJECT
    assert (target.type, target.address) == (TargetType.REPOSITORY, "https://github.com/acme/shop")


def test_adding_an_asset_starts_no_scan(
    world: World,  # noqa: F811
    queue: FakeQueue,  # noqa: F811
) -> None:
    add_asset(world)
    assert queue.sent == []
    assert world.db.scalar(select(func.count(Sweep.id))) == 0


def test_an_edit_changes_the_primary_target(world: World) -> None:  # noqa: F811
    asset_id = add_asset(world)
    changes = {"name": "Renamed", "target": "https://github.com/acme/other", "scan_types": ["code"]}
    assert call(world, "PATCH", f"/api/v1/assets/{asset_id}", changes).status_code == 200
    world.db.expire_all()
    assert world.db.get_one(Target, uuid.UUID(asset_id)).address == changes["target"]


def test_a_sweep_is_linked_to_the_target_and_both_go_with_the_asset(
    world: World,  # noqa: F811
) -> None:
    asset_id = add_asset(world)
    assert start(world, asset_id).status_code == 201
    sweep = world.db.scalars(select(Sweep)).one()
    assert sweep.target_id == uuid.UUID(asset_id)
    world.db.delete(world.db.get_one(Asset, uuid.UUID(asset_id)))
    world.db.commit()
    assert world.db.scalar(select(func.count(Target.id))) == 0


def test_migrating_existing_data_keeps_it_and_links_it(
    world: World,  # noqa: F811
    engine: Engine,
    database_url: str,
) -> None:
    ids = {"repository": add_asset(world)}
    assert start(world, ids["repository"]).status_code == 201
    for kind, extra in (
        ("web_app", {"target": "https://shop.example.com", "environment": "production"}),
        ("cloud_account", {"target": "123456789012", "platform": "aws"}),
    ):
        scans = ["dynamic"] if kind == "web_app" else ["infrastructure"]
        body = {"kind": kind, "name": kind, "scan_types": scans, **extra}
        ids[kind] = call(world, "POST", f"{SCOPES}/{world.scope}/assets", body).json()["id"]
    world.db.add(
        Finding(
            asset_id=uuid.UUID(ids["repository"]),
            target_id=uuid.UUID(ids["repository"]),
            target="https://github.com/acme/old-address",
            scanner="secrets-gitleaks",
            rule_id="r", title="t", severity="high", path="a", line=1, evidence="e",
            explanation="x", guidance="g", proof_status="unconfirmed", proof_reason="p",
            fingerprint="f" * 64,
        )
    )  # fmt: skip
    # A proven address must still be proven after the move there and back.
    proven = world.db.get_one(Target, uuid.UUID(ids["web_app"]))
    proven.verification_status = VerificationStatus.VERIFIED
    proven.verified_target = proven.address
    world.db.commit()
    token = proven.verification_token
    before = {name: _count(world.db, name) for name in ("assets", "sweeps", "findings")}
    world.db.close()
    engine.dispose()

    config = alembic_config(database_url)
    command.downgrade(config, "0013")
    assert "targets" not in inspect(engine).get_table_names()
    engine.dispose()
    command.upgrade(config, "head")

    with Session(engine) as db:
        assert {name: _count(db, name) for name in before} == before
        for kind, (category, target_type) in KINDS.items():
            asset = db.get_one(Asset, uuid.UUID(ids[kind]))
            target = db.get_one(Target, asset.id)
            assert asset.kind is AssetKind(kind)
            assert (asset.category, target.type) == (category, target_type)
            assert asset.primary is target
        web = db.get_one(Target, uuid.UUID(ids["web_app"]))
        assert (web.address, web.environment) == ("https://shop.example.com", "production")
        assert web.proof_state(datetime.now(UTC)) is VerificationStatus.VERIFIED
        assert (web.verification_token, web.scan_types) == (token, ["dynamic"])
        cloud = db.get_one(Target, uuid.UUID(ids["cloud_account"]))
        assert (cloud.address, cloud.platform) == ("123456789012", "aws")
        repository = uuid.UUID(ids["repository"])
        assert db.scalars(select(Sweep.target_id)).one() == repository
        finding = db.scalars(select(Finding)).one()
        assert finding.target_id == repository
        assert finding.target == "https://github.com/acme/old-address"
        for plan in db.scalars(select(Plan)):
            assert plan.limits["targets_per_asset"] == 5


def test_a_target_with_history_cannot_be_removed_on_its_own(world: World) -> None:  # noqa: F811
    asset_id = add_asset(world)
    assert start(world, asset_id).status_code == 201
    with pytest.raises(IntegrityError):
        world.db.execute(delete(Target).where(Target.id == uuid.UUID(asset_id)))
    world.db.rollback()
    assert call(world, "DELETE", f"/api/v1/assets/{asset_id}").status_code in (204, 409)


def _count(db: Session, table: str) -> int:
    return db.scalar(select(func.count()).select_from(Base.metadata.tables[table])) or 0
