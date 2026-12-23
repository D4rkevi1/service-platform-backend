"""remove password hashes stored in the change history

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op

revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for column in ("datos_anteriores", "datos_nuevos", "campos_modificados"):
        op.execute(
            f"UPDATE seguridad.tbl_historico_cambios "
            f"SET {column} = {column} - 'password_hash' "
            f"WHERE jsonb_typeof({column}) IN ('object', 'array')"
        )


def downgrade() -> None:
    """The removed hashes are not restored."""
    pass
