"""verified target

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("assets", sa.Column("verified_target", sa.String(length=2048), nullable=True))


def downgrade() -> None:
    op.drop_column("assets", "verified_target")
