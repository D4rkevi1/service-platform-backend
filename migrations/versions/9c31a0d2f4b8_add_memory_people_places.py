"""add memory people places

Revision ID: 9c31a0d2f4b8
Revises: 8fd4421b6c72
Create Date: 2026-04-30
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "9c31a0d2f4b8"
down_revision: Union[str, None] = "8fd4421b6c72"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tbl_memory_people",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("relationship", sa.String(length=100), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("confirmed_by_user", sa.Boolean(), nullable=False),
        sa.Column("date_created", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_modified", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        schema="seguridad",
    )
    op.create_index(
        op.f("ix_seguridad_tbl_memory_people_id"),
        "tbl_memory_people",
        ["id"],
        unique=False,
        schema="seguridad",
    )
    op.create_index(
        op.f("ix_seguridad_tbl_memory_people_user_id"),
        "tbl_memory_people",
        ["user_id"],
        unique=False,
        schema="seguridad",
    )

    op.create_table(
        "tbl_memory_places",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("place_type", sa.String(length=80), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("address_label", sa.String(length=250), nullable=True),
        sa.Column("city", sa.String(length=120), nullable=True),
        sa.Column("latitude", sa.String(length=50), nullable=True),
        sa.Column("longitude", sa.String(length=50), nullable=True),
        sa.Column("confirmed_by_user", sa.Boolean(), nullable=False),
        sa.Column("date_created", sa.DateTime(timezone=True), nullable=True),
        sa.Column("date_modified", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        schema="seguridad",
    )
    op.create_index(
        op.f("ix_seguridad_tbl_memory_places_id"),
        "tbl_memory_places",
        ["id"],
        unique=False,
        schema="seguridad",
    )
    op.create_index(
        op.f("ix_seguridad_tbl_memory_places_user_id"),
        "tbl_memory_places",
        ["user_id"],
        unique=False,
        schema="seguridad",
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_seguridad_tbl_memory_places_user_id"),
        table_name="tbl_memory_places",
        schema="seguridad",
    )
    op.drop_index(
        op.f("ix_seguridad_tbl_memory_places_id"),
        table_name="tbl_memory_places",
        schema="seguridad",
    )
    op.drop_table("tbl_memory_places", schema="seguridad")
    op.drop_index(
        op.f("ix_seguridad_tbl_memory_people_user_id"),
        table_name="tbl_memory_people",
        schema="seguridad",
    )
    op.drop_index(
        op.f("ix_seguridad_tbl_memory_people_id"),
        table_name="tbl_memory_people",
        schema="seguridad",
    )
    op.drop_table("tbl_memory_people", schema="seguridad")
