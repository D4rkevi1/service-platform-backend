"""add token indexes

Revision ID: 1f16c7a65e15
Revises: d927dc24bec3
Create Date: 2026-04-28 17:39:01.429908

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '1f16c7a65e15'
down_revision: Union[str, Sequence[str], None] = 'd927dc24bec3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_tbl_tokens_token "
        "ON seguridad.tbl_tokens (token)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_tbl_tokens_user_type_active "
        "ON seguridad.tbl_tokens (usuario_id, tipo, usado)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_tbl_tokens_expiration_active "
        "ON seguridad.tbl_tokens (fecha_expiracion, usado)"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP INDEX IF EXISTS seguridad.ix_tbl_tokens_expiration_active")
    op.execute("DROP INDEX IF EXISTS seguridad.ix_tbl_tokens_user_type_active")
    op.execute("DROP INDEX IF EXISTS seguridad.ix_tbl_tokens_token")
