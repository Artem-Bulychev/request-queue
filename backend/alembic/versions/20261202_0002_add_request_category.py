"""Add optional request category.

Revision ID: 20261202_0002
Revises: 20261202_0001
Create Date: 2026-12-02
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261202_0002"
down_revision: str | None = "20261202_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("requests", sa.Column("category", sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column("requests", "category")
