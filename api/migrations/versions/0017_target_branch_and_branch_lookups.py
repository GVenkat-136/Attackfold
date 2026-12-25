"""A branch for each source target, and branch lists for repositories not yet added.

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("targets", sa.Column("branch", sa.String(200)))
    now = sa.func.now()
    op.create_table(
        "branch_lookups",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.Column("scope_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("listed_at", sa.DateTime(timezone=True)),
        sa.Column("branches", sa.JSON(), nullable=False),
        sa.Column("error", sa.String(300)),
        sa.ForeignKeyConstraint(["scope_id"], ["scopes.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("scope_id", "url"),
    )


def downgrade() -> None:
    op.drop_table("branch_lookups")
    op.drop_column("targets", "branch")
