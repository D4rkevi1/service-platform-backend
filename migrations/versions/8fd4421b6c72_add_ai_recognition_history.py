"""add ai recognition history

Revision ID: 8fd4421b6c72
Revises: 6b7d2f4a9c10
Create Date: 2026-04-30
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "8fd4421b6c72"
down_revision: Union[str, None] = "6b7d2f4a9c10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tbl_ai_recognition_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("mode", sa.String(length=30), nullable=False),
        sa.Column("provider", sa.String(length=100), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("fallback", sa.Boolean(), nullable=False),
        sa.Column("result_summary", sa.Text(), nullable=False),
        sa.Column("items", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("date_created", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        schema="seguridad",
    )
    op.create_index(
        op.f("ix_seguridad_tbl_ai_recognition_history_id"),
        "tbl_ai_recognition_history",
        ["id"],
        unique=False,
        schema="seguridad",
    )
    op.create_index(
        op.f("ix_seguridad_tbl_ai_recognition_history_user_id"),
        "tbl_ai_recognition_history",
        ["user_id"],
        unique=False,
        schema="seguridad",
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_seguridad_tbl_ai_recognition_history_user_id"),
        table_name="tbl_ai_recognition_history",
        schema="seguridad",
    )
    op.drop_index(
        op.f("ix_seguridad_tbl_ai_recognition_history_id"),
        table_name="tbl_ai_recognition_history",
        schema="seguridad",
    )
    op.drop_table("tbl_ai_recognition_history", schema="seguridad")
