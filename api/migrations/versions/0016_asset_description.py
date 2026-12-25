"""A description for each Asset.

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    column = sa.Column("description", sa.String(1000), server_default="", nullable=False)
    op.add_column("assets", column)


def downgrade() -> None:
    op.drop_column("assets", "description")
