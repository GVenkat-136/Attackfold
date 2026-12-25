"""Scans, proof, versions and findings belong to a target.

The old columns on assets stay, unused, so this can be undone.

Revision ID: 0015
Revises: 0014
"""

from typing import Any

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

STATUSES = ("unverified", "checking", "verified", "failed")
TYPE_OF_KIND = {
    "repository": "repository",
    "web_app": "web",
    "api": "api",
    "mobile_app": "mobile_build",
    "cloud_account": "cloud_account",
    "ai_model": "ai_endpoint",
}
# Name, type, and whether a value is required.
MOVED: tuple[tuple[str, sa.types.TypeEngine[Any], bool], ...] = (
    ("scan_types", sa.JSON(), True),
    ("verify_secrets", sa.Boolean(), True),
    ("verification_token", sa.String(64), True),
    ("verification_status", sa.String(20), True),
    ("verification_message", sa.String(300), False),
    ("verified_at", sa.DateTime(timezone=True), False),
    ("verified_target", sa.String(2048), False),
    ("check_requested_at", sa.DateTime(timezone=True), False),
    ("check_window_started_at", sa.DateTime(timezone=True), False),
    ("checks_in_window", sa.Integer(), True),
)
SHARED = ("platform", "environment", "exposure")
REQUIRED_ON_ASSETS = (
    "target",
    "scan_types",
    "verification_token",
    "verification_status",
    "checks_in_window",
)

_NAMES = [name for name, _, _ in MOVED]
assets = sa.table("assets", *(sa.column(n) for n in ("id", "kind", "target", *SHARED, *_NAMES)))
targets = sa.table(
    "targets",
    *(sa.column(n) for n in ("id", "asset_id", "type", "address", *SHARED, *_NAMES)),
)


def _link(table: str, ondelete: str | None) -> None:
    name = f"fk_{table}_target_id_targets"
    op.drop_constraint(op.f(name), table, type_="foreignkey")
    op.create_foreign_key(op.f(name), table, "targets", ["target_id"], ["id"], ondelete=ondelete)


def _hold_assets() -> None:
    """Nothing may change an Asset while its values are being copied."""
    op.execute(sa.text("LOCK TABLE assets IN EXCLUSIVE MODE"))


def upgrade() -> None:
    _hold_assets()
    for name, kind, _ in MOVED:
        op.add_column("targets", sa.Column(name, kind))

    # An Asset added by older code since 0014 has no target yet.
    op.execute(
        targets.insert().from_select(
            ["id", "asset_id", "type", "address"],
            sa.select(
                assets.c.id,
                assets.c.id,
                sa.case(TYPE_OF_KIND, value=assets.c.kind),
                assets.c.target,
            ).where(~sa.exists().where(targets.c.id == assets.c.id)),
        )
    )
    values = {name: assets.c[name] for name in (*SHARED, *_NAMES)}
    op.execute(
        targets.update()
        .values(address=assets.c.target, **values)
        .where(targets.c.id == assets.c.id)
    )
    for name, _, required in MOVED:
        if required:
            default = sa.false() if name == "verify_secrets" else None
            op.alter_column("targets", name, nullable=False, server_default=default)
    op.create_check_constraint(
        op.f("ck_targets_verification_status"),
        "targets",
        sa.column("verification_status").in_(STATUSES),
    )
    for name in REQUIRED_ON_ASSETS:
        op.alter_column("assets", name, nullable=True)

    for table in ("sweeps", "findings", "version_lists"):
        linked = sa.table(table, sa.column("asset_id"), sa.column("target_id"))
        unlinked = linked.c.target_id.is_(None)
        op.execute(linked.update().values(target_id=linked.c.asset_id).where(unlinked))
        op.alter_column(table, "target_id", nullable=False)
    # A target with history cannot be removed on its own. Removing its Asset removes both.
    _link("sweeps", None)
    _link("findings", None)
    _link("version_lists", "CASCADE")

    op.drop_constraint(op.f("uq_findings_asset_id"), "findings", type_="unique")
    op.create_unique_constraint(
        op.f("uq_findings_target_id"), "findings", ["target_id", "target", "fingerprint"]
    )
    op.create_index(op.f("ix_findings_asset_id"), "findings", ["asset_id"])
    op.drop_constraint(op.f("uq_version_lists_asset_id"), "version_lists", type_="unique")
    op.drop_index(op.f("ix_version_lists_target_id"), table_name="version_lists")
    op.create_unique_constraint(op.f("uq_version_lists_target_id"), "version_lists", ["target_id"])
    op.create_index(op.f("ix_version_lists_asset_id"), "version_lists", ["asset_id"])


def downgrade() -> None:
    _hold_assets()
    op.drop_index(op.f("ix_version_lists_asset_id"), table_name="version_lists")
    op.drop_constraint(op.f("uq_version_lists_target_id"), "version_lists", type_="unique")
    op.create_index(op.f("ix_version_lists_target_id"), "version_lists", ["target_id"])
    op.create_unique_constraint(op.f("uq_version_lists_asset_id"), "version_lists", ["asset_id"])
    op.drop_index(op.f("ix_findings_asset_id"), table_name="findings")
    op.drop_constraint(op.f("uq_findings_target_id"), "findings", type_="unique")
    op.create_unique_constraint(
        op.f("uq_findings_asset_id"), "findings", ["asset_id", "target", "fingerprint"]
    )
    for table in ("sweeps", "findings", "version_lists"):
        _link(table, "SET NULL")
        op.alter_column(table, "target_id", nullable=True)

    values = {name: targets.c[name] for name in (*SHARED, *_NAMES)}
    op.execute(
        assets.update()
        .values(target=targets.c.address, **values)
        .where(assets.c.id == targets.c.id)
    )
    for name in REQUIRED_ON_ASSETS:
        op.alter_column("assets", name, nullable=False)
    op.drop_constraint(op.f("ck_targets_verification_status"), "targets", type_="check")
    for name, _, _ in reversed(MOVED):
        op.drop_column("targets", name)
