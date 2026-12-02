"""Create requests table.

Revision ID: 20261202_0001
Revises:
Create Date: 2026-12-02
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "20261202_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    request_status = sa.Enum("queued", "processing", "done", "failed", name="request_status")
    op.create_table(
        "requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", request_status, server_default="queued", nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_requests_status_created_at",
        "requests",
        ["status", "created_at"],
        unique=False,
    )
    op.execute(
        sa.text(
            """
            INSERT INTO requests (id, title, description, status, error_message)
            VALUES
                (
                    '6a20a1b3-2a7f-4efb-9e21-0098a12c3c01',
                    'Пример: вопрос по оплате',
                    'Подскажите, когда будет доступен счёт за текущий месяц.',
                    'done',
                    NULL
                ),
                (
                    '6a20a1b3-2a7f-4efb-9e21-0098a12c3c02',
                    'Пример: ошибка импорта',
                    'При загрузке файла появляется ошибка формата.',
                    'failed',
                    'Пример ошибки обработки'
                )
            """
        )
    )


def downgrade() -> None:
    op.drop_index("ix_requests_status_created_at", table_name="requests")
    op.drop_table("requests")
    sa.Enum(name="request_status").drop(op.get_bind(), checkfirst=True)
