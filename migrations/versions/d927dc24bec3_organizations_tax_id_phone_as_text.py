"""organizations tax id phone as text

Revision ID: d927dc24bec3
Revises: 8f0acf3320d4
Create Date: 2026-04-28 09:42:05.452314

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd927dc24bec3'
down_revision: Union[str, Sequence[str], None] = '8f0acf3320d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        "tbl_organizations",
        "tax_id",
        existing_type=sa.Integer(),
        type_=sa.String(length=50),
        existing_nullable=False,
        postgresql_using="tax_id::varchar",
        schema="seguridad",
    )
    op.alter_column(
        "tbl_organizations",
        "phone",
        existing_type=sa.Integer(),
        type_=sa.String(length=20),
        existing_nullable=True,
        postgresql_using="phone::varchar",
        schema="seguridad",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        "tbl_organizations",
        "phone",
        existing_type=sa.String(length=20),
        type_=sa.Integer(),
        existing_nullable=True,
        postgresql_using="phone::integer",
        schema="seguridad",
    )
    op.alter_column(
        "tbl_organizations",
        "tax_id",
        existing_type=sa.String(length=50),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using="tax_id::integer",
        schema="seguridad",
    )
