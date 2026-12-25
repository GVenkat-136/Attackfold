"""Targets, components and categories for Assets. Only adds; moves nothing.

Revision ID: 0014
Revises: 0013
"""

import uuid

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None

TARGETS_PER_ASSET = 5
LINKED = ("sweeps", "findings", "version_lists")
CATEGORY_OF_KIND = {
    "repository": "code_project",
    "web_app": "web_application",
    "api": "api",
    "mobile_app": "mobile_application",
    "cloud_account": "infrastructure",
    "ai_model": "ai_application",
}
TYPE_OF_KIND = {
    "repository": "repository",
    "web_app": "web",
    "api": "api",
    "mobile_app": "mobile_build",
    "cloud_account": "cloud_account",
    "ai_model": "ai_endpoint",
}
TYPES = (*TYPE_OF_KIND.values(), "network", "image")

assets = sa.table(
    "assets",
    *(sa.column(name) for name in ("id", "kind", "category", "target", "platform")),
    *(sa.column(name) for name in ("environment", "exposure")),
)
plans = sa.table("plans", sa.column("name", sa.String()), sa.column("limits", sa.JSON()))


def _base() -> list[sa.Column]:  # type: ignore[type-arg]
    now = sa.func.now()
    return [
        sa.Column("id", sa.Uuid(), primary_key=True, default=uuid.uuid4),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
    ]


def _one_of(column: str, values: tuple[str, ...]) -> sa.ColumnElement[bool]:
    return sa.column(column).in_(values)


def _set_target_limit(limit: int | None) -> None:
    bind = op.get_bind()
    for name, current in bind.execute(sa.select(plans.c.name, plans.c.limits)).all():
        updated = {key: value for key, value in current.items() if key != "targets_per_asset"}
        if limit is not None:
            updated["targets_per_asset"] = limit
        bind.execute(plans.update().where(plans.c.name == name).values(limits=updated))


def upgrade() -> None:
    op.create_table(
        "components",
        *_base(),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("asset_id", "name"),
    )
    op.create_table(
        "targets",
        *_base(),
        sa.Column("asset_id", sa.Uuid(), nullable=False),
        sa.Column("component_id", sa.Uuid()),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("address", sa.String(2048), nullable=False),
        sa.Column("platform", sa.String(16)),
        sa.Column("environment", sa.String(12)),
        sa.Column("exposure", sa.String(10)),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["component_id"], ["components.id"], ondelete="SET NULL"),
        sa.CheckConstraint(_one_of("type", TYPES), name="type"),
    )
    op.create_index("ix_targets_asset_id", "targets", ["asset_id"])
    op.create_index("ix_targets_component_id", "targets", ["component_id"])

    op.add_column("assets", sa.Column("category", sa.String(20)))
    op.execute(assets.update().values(category=sa.case(CATEGORY_OF_KIND, value=assets.c.kind)))
    op.alter_column("assets", "category", nullable=False)
    op.create_check_constraint(
        "category", "assets", _one_of("category", tuple(CATEGORY_OF_KIND.values()))
    )

    copied = ("platform", "environment", "exposure")
    targets = sa.table(
        "targets",
        *(sa.column(name) for name in ("id", "asset_id", "type", "address", *copied)),
    )
    op.execute(
        targets.insert().from_select(
            ["id", "asset_id", "type", "address", *copied],
            sa.select(
                assets.c.id,
                assets.c.id,
                sa.case(TYPE_OF_KIND, value=assets.c.kind),
                assets.c.target,
                *(assets.c[name] for name in copied),
            ),
        )
    )

    for name in LINKED:
        op.add_column(name, sa.Column("target_id", sa.Uuid()))
        table = sa.table(name, sa.column("asset_id"), sa.column("target_id"))
        op.execute(table.update().values(target_id=table.c.asset_id))
        op.create_foreign_key(
            f"fk_{name}_target_id_targets", name, "targets", ["target_id"], ["id"],
            ondelete="SET NULL",
        )  # fmt: skip
        op.create_index(f"ix_{name}_target_id", name, ["target_id"])

    _set_target_limit(TARGETS_PER_ASSET)


def downgrade() -> None:
    _set_target_limit(None)
    for name in LINKED:
        op.drop_index(f"ix_{name}_target_id", table_name=name)
        op.drop_constraint(f"fk_{name}_target_id_targets", name, type_="foreignkey")
        op.drop_column(name, "target_id")
    op.drop_constraint(op.f("ck_assets_category"), "assets", type_="check")
    op.drop_column("assets", "category")
    op.drop_table("targets")
    op.drop_table("components")
