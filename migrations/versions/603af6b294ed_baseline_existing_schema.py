"""baseline existing schema

Revision ID: 603af6b294ed
Revises:
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '603af6b294ed'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # 1. Incidents table
    op.create_table(
        "incidents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("service", sa.String(length=100), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("anomaly_type", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("detected_at", sa.DateTime(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("observed_value", sa.Float(), nullable=True),
        sa.Column("baseline_value", sa.Float(), nullable=True),
        sa.Column("z_score", sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint("id")
    )

    op.create_index(
        "ix_incidents_id",
        "incidents",
        ["id"],
        unique=False
    )

    op.create_index(
        "ix_incidents_service",
        "incidents",
        ["service"],
        unique=False
    )

    # 2. Service dependencies table
    op.create_table(
        "service_dependencies",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("service", sa.String(length=100), nullable=False),
        sa.Column("depends_on", sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "service",
            "depends_on",
            name="uq_service_dependency_pair"
        ),
        sa.CheckConstraint(
            "service != depends_on",
            name="ck_service_not_self_dependent"
        )
    )

    op.create_index(
        "ix_service_dependencies_id",
        "service_dependencies",
        ["id"],
        unique=False
    )

    op.create_index(
        "ix_service_dependencies_service",
        "service_dependencies",
        ["service"],
        unique=False
    )

    op.create_index(
        "ix_service_dependencies_depends_on",
        "service_dependencies",
        ["depends_on"],
        unique=False
    )

    # 3. Logs table (before event_id migration)
    op.create_table(
        "logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(), nullable=False),
        sa.Column("service", sa.String(length=100), nullable=False),
        sa.Column("level", sa.String(length=20), nullable=False),
        sa.Column("message", sa.String(length=5000), nullable=False),
        sa.Column(
            "source",
            sa.String(length=200),
            server_default="unknown",
            nullable=True
        ),
        sa.PrimaryKeyConstraint("id")
    )

    op.create_index(
        "ix_logs_id",
        "logs",
        ["id"],
        unique=False
    )


def downgrade() -> None:

    op.drop_index("ix_logs_id", table_name="logs")
    op.drop_table("logs")

    op.drop_index(
        "ix_service_dependencies_depends_on",
        table_name="service_dependencies"
    )
    op.drop_index(
        "ix_service_dependencies_service",
        table_name="service_dependencies"
    )
    op.drop_index(
        "ix_service_dependencies_id",
        table_name="service_dependencies"
    )
    op.drop_table("service_dependencies")

    op.drop_index(
        "ix_incidents_service",
        table_name="incidents"
    )
    op.drop_index(
        "ix_incidents_id",
        table_name="incidents"
    )
    op.drop_table("incidents")