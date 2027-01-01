
"""add unique event id to logs

Revision ID: f207180fa1a6
Revises: 603af6b294ed
"""

import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'f207180fa1a6'
down_revision: Union[str, Sequence[str], None] = '603af6b294ed'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add a nullable column first for existing records.
    op.add_column(
        "logs",
        sa.Column("event_id", sa.String(length=36), nullable=True)
    )

    # 2. Give every existing log a different UUID.
    connection = op.get_bind()

    log_ids = connection.execute(
        sa.text("SELECT id FROM logs")
    ).fetchall()

    for row in log_ids:
        connection.execute(
            sa.text(
                "UPDATE logs SET event_id = :event_id WHERE id = :id"
            ),
            {
                "event_id": str(uuid.uuid4()),
                "id": row[0],
            }
        )

    # 3. Make event_id mandatory and unique.
    with op.batch_alter_table("logs") as batch_op:
        batch_op.alter_column(
            "event_id",
            existing_type=sa.String(length=36),
            nullable=False
        )

        batch_op.create_unique_constraint(
            "uq_logs_event_id",
            ["event_id"]
        )


def downgrade() -> None:
    with op.batch_alter_table("logs") as batch_op:
        batch_op.drop_constraint(
            "uq_logs_event_id",
            type_="unique"
        )

        batch_op.drop_column("event_id")
