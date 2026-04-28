"""baseline current schema

Revision ID: 8f0acf3320d4
Revises:
Create Date: 2026-04-28 09:40:22.303975

"""
from typing import Sequence, Union

# revision identifiers, used by Alembic.
revision: str = '8f0acf3320d4'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Mark the current database schema as Alembic-managed."""
    pass


def downgrade() -> None:
    """This baseline has no downgrade operation."""
    pass
