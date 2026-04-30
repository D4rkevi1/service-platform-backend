"""Add platform owner flag to organizations.

Revision ID: 6b7d2f4a9c10
Revises: 1f16c7a65e15
Create Date: 2026-04-29
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "6b7d2f4a9c10"
down_revision: Union[str, None] = "1f16c7a65e15"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "tbl_organizations",
        sa.Column(
            "is_platform_owner",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        schema="seguridad",
    )
    op.alter_column(
        "tbl_organizations",
        "is_platform_owner",
        server_default=None,
        schema="seguridad",
    )


def downgrade() -> None:
    op.drop_column(
        "tbl_organizations",
        "is_platform_owner",
        schema="seguridad",
    )
