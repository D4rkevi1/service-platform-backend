"""baseline current schema

Revision ID: 8f0acf3320d4
Revises:
Create Date: 2026-04-28 09:40:22.303975

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '8f0acf3320d4'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA = "seguridad"


def _pk(type_=sa.Integer):
    return sa.Column("id", type_(), primary_key=True)


def _fk(name, target, **kwargs):
    return sa.Column(name, sa.Integer(), sa.ForeignKey(f"{SCHEMA}.{target}.id"), **kwargs)


def _text(name, length, **kwargs):
    return sa.Column(name, sa.String(length), **kwargs)


def _date(name, timezone=False, **kwargs):
    return sa.Column(name, sa.DateTime(timezone=timezone), **kwargs)


def _catalog_columns():
    return (
        _text("creator_user", 100, nullable=False),
        _date("date_created"),
        _date("date_modified"),
    )


def _tables():
    return [
        ("pa_parameters", [
            _pk(),
            _text("tipo", 100, nullable=False),
            _text("codigo", 50, nullable=False),
            _text("descripcion", 150, nullable=False),
            *_catalog_columns(),
        ]),
        ("pa_tipos_documento", [
            _pk(),
            _text("codigo", 50, nullable=False),
            _text("descripcion", 150, nullable=False),
            *_catalog_columns(),
        ]),
        ("pa_roles_org", [
            _pk(),
            _text("role", 100, nullable=False),
            _text("Detalle", 100, nullable=False),
            *_catalog_columns(),
        ]),
        ("pa_notification_templates", [
            _pk(),
            _text("codigo", 100, nullable=False),
            _text("canal", 50, nullable=False),
            _text("asunto", 255, nullable=False),
            sa.Column("cuerpo_html", sa.Text(), nullable=False),
            sa.Column("activo", sa.Boolean()),
            _text("created_by", 100),
            _date("date_created"),
            _date("date_modified"),
            sa.UniqueConstraint("codigo", name="uq_template_codigo"),
        ]),
        ("tbl_users", [
            _pk(),
            _text("nombre", 100, nullable=False),
            _text("apellido", 100, nullable=False),
            _text("correo", 150, nullable=False, unique=True),
            _text("correo_alterno", 150, nullable=False),
            _text("celular", 20, nullable=False),
            _text("foto_perfil", 255),
            sa.Column("fecha_nacimiento", sa.Date(), nullable=False),
            _text("user", 100, nullable=False),
            _text("password_hash", 255, nullable=False),
            _fk("status_id", "pa_parameters", nullable=False),
            sa.Column("is_verified", sa.Boolean(), nullable=False),
            _text("tipo_persona", 100, nullable=False),
            _date("date_created"),
            _date("date_modified"),
            _date("date_verified"),
        ]),
        ("tbl_organizations", [
            _pk(),
            _text("business_name", 200, nullable=False),
            _fk("type_id", "pa_tipos_documento", nullable=False),
            # Integer here; revision d927dc24bec3 turns both into text.
            sa.Column("tax_id", sa.Integer(), nullable=False, unique=True),
            _text("admin_email", 150, nullable=False),
            sa.Column("phone", sa.Integer()),
            _text("address", 250),
            sa.Column("is_active", sa.Boolean()),
            _date("date_created"),
            _date("date_modified"),
        ]),
        ("tbl_organization_users", [
            _pk(),
            _fk("organization_id", "tbl_organizations", nullable=False),
            _fk("user_id", "tbl_users", nullable=False),
            _fk("role", "pa_roles_org", nullable=False),
            sa.Column("is_active", sa.Boolean()),
            _date("date_created"),
            _date("date_modified"),
        ]),
        ("tbl_client_config", [
            _pk(),
            _fk("organization_id", "tbl_organizations", unique=True),
            _text("session_mode", 20),
            sa.Column("max_sessions", sa.Integer()),
            _date("created_at"),
            _date("updated_at"),
        ]),
        ("tbl_tokens", [
            _pk(sa.BigInteger),
            _fk("usuario_id", "tbl_users", nullable=False),
            _text("tipo", 50, nullable=False),
            _text("token", 255, nullable=False),
            _date("fecha_expiracion", True, nullable=False),
            sa.Column("usado", sa.Boolean(), nullable=False),
            _date("date_created", True),
            _date("date_used", True),
        ]),
        ("tbl_auditoria", [
            _pk(),
            _text("modulo", 100, nullable=False),
            _text("accion", 100, nullable=False),
            sa.Column("entidad_id", sa.Integer()),
            sa.Column("usuario_id", sa.Integer()),
            sa.Column("detalle", sa.Text()),
            _text("ip_address", 100),
            _text("request_id", 100),
            _date("date_created", True),
        ]),
        ("tbl_historico_cambios", [
            _pk(sa.BigInteger),
            _text("modulo", 100, nullable=False),
            _text("tabla", 100, nullable=False),
            sa.Column("registro_id", sa.Integer(), nullable=False),
            _text("accion", 100, nullable=False),
            sa.Column("campos_modificados", postgresql.JSONB()),
            sa.Column("datos_anteriores", postgresql.JSONB()),
            sa.Column("datos_nuevos", postgresql.JSONB()),
            sa.Column("usuario_id", sa.Integer()),
            _text("ip_address", 100),
            _text("request_id", 100),
            _date("date_created", True),
        ]),
    ]


def upgrade() -> None:
    """Create the schema; tables that already exist are left untouched."""
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
    inspector = sa.inspect(op.get_bind())

    for name, columns in _tables():
        if inspector.has_table(name, schema=SCHEMA):
            continue

        op.create_table(name, *columns, schema=SCHEMA)
        op.create_index(f"ix_{SCHEMA}_{name}_id", name, ["id"], schema=SCHEMA)


def downgrade() -> None:
    """This baseline has no downgrade operation."""
    pass
