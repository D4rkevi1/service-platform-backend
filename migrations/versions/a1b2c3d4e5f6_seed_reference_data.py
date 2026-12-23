"""seed reference data

Revision ID: a1b2c3d4e5f6
Revises: 1f16c7a65e15
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "1f16c7a65e15"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# The code relies on these ids (1 = active, 2 = inactive).
USER_STATUSES = [
    (1, "ACTIVO", "Usuario Activo"),
    (2, "INACTIVO", "Usuario Inactivo"),
    (3, "BLOQUEADO", "Usuario Bloqueado"),
]

DOCUMENT_TYPES = ["NIT", "CC", "PA", "CE"]

ROLES = [
    ("SUPER_ADMIN", "Control total del sistema"),
    ("ADMIN", "Administrador de organización"),
    ("MANAGER", "Gestión y supervisión de procesos"),
    ("OPERATOR", "Ejecuta procesos operativos"),
    ("USER", "Usuario básico del sistema"),
    ("VIEWER", "Solo lectura"),
    ("AUDITOR", "Acceso a logs y auditoría"),
    ("SUPPORT", "Soporte técnico"),
]

TEMPLATES = [
    (
        "VERIFY_EMAIL",
        "Verificación de correo",
        """\
<html>
  <body style="font-family: Arial, sans-serif; padding: 20px; line-height: 1.6;">
    <div style="max-width: 600px; margin: auto; border: 1px solid #e5e5e5; border-radius: 12px; padding: 30px;">

      <h2 style="margin-bottom: 20px;">
        Hola {{nombre}}
      </h2>

      <p>
        Gracias por registrarte en <strong>Blackadia</strong>.
      </p>

      <p>
        Para activar tu cuenta, haz clic en el siguiente botón:
      </p>

      <a href="{{link}}"
         style="
            display: inline-block;
            padding: 12px 24px;
            margin-top: 15px;
            background-color: #111827;
            color: white;
            text-decoration: none;
            border-radius: 8px;
            font-weight: bold;
         ">
         Verificar correo
      </a>

      <p style="margin-top: 30px; font-size: 12px; color: #666;">
        Si no solicitaste este registro, puedes ignorar este mensaje.
      </p>

    </div>
  </body>
</html>""",
    ),
    (
        "RESET_PASSWORD",
        "Recuperación de contraseña",
        """\
<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Haz clic aquí para restablecer tu contraseña:</p>
            <a href="{{link}}">Recuperar contraseña</a>
            <p>Este enlace expira en 30 minutos.</p>
        </body>
     </html>""",
    ),
    (
        "WELCOME_USER",
        "Bienvenido a la plataforma",
        """\
<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu cuenta fue creada exitosamente.</p>
        </body>
     </html>""",
    ),
    (
        "PASSWORD_CHANGED",
        "Contraseña actualizada",
        """\
<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu contraseña fue actualizada correctamente.</p>
        </body>
     </html>""",
    ),
    (
        "LOGIN_ALERT",
        "Nuevo inicio de sesión detectado",
        """\
<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Fecha: {{fecha}}</p>
            <p>IP: {{ip}}</p>
        </body>
     </html>""",
    ),
    (
        "ACCOUNT_LOCKED",
        "Cuenta bloqueada",
        """\
<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu cuenta ha sido bloqueada por seguridad.</p>
        </body>
     </html>""",
    ),
    (
        "USER_DELETED",
        "Cuenta inactivada",
        """\
<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu cuenta ha sido inactivada.</p>
        </body>
     </html>""",
    ),
]


def _run(sql: str, **params):
    op.get_bind().execute(sa.text(sql), params)


def upgrade() -> None:
    """Insert catalog rows that are missing; existing rows are not modified."""
    for status_id, code, description in USER_STATUSES:
        _run(
            "INSERT INTO seguridad.pa_parameters "
            "(id, tipo, codigo, descripcion, creator_user, date_created, date_modified) "
            "VALUES (:id, 'estado_usuario', :code, :description, 'system', NOW(), NOW()) "
            "ON CONFLICT (id) DO NOTHING",
            id=status_id,
            code=code,
            description=description,
        )

    _run(
        "SELECT setval(pg_get_serial_sequence('seguridad.pa_parameters', 'id'), "
        "(SELECT MAX(id) FROM seguridad.pa_parameters))"
    )

    for code in DOCUMENT_TYPES:
        _run(
            "INSERT INTO seguridad.pa_tipos_documento "
            "(codigo, descripcion, creator_user, date_created, date_modified) "
            "SELECT CAST(:code AS VARCHAR), 'Tipos de documento', 'system', NOW(), NOW() "
            "WHERE NOT EXISTS "
            "(SELECT 1 FROM seguridad.pa_tipos_documento WHERE codigo = :code)",
            code=code,
        )

    for role, detail in ROLES:
        _run(
            'INSERT INTO seguridad.pa_roles_org '
            '(role, "Detalle", creator_user, date_created, date_modified) '
            "SELECT CAST(:role AS VARCHAR), CAST(:detail AS VARCHAR), 'system', NOW(), NOW() "
            "WHERE NOT EXISTS (SELECT 1 FROM seguridad.pa_roles_org WHERE role = :role)",
            role=role,
            detail=detail,
        )

    for code, subject, html in TEMPLATES:
        _run(
            "INSERT INTO seguridad.pa_notification_templates "
            "(codigo, canal, asunto, cuerpo_html, activo, date_created, date_modified) "
            "SELECT CAST(:code AS VARCHAR), 'EMAIL', CAST(:subject AS VARCHAR), "
            "CAST(:html AS TEXT), TRUE, NOW(), NOW() "
            "WHERE NOT EXISTS "
            "(SELECT 1 FROM seguridad.pa_notification_templates WHERE codigo = :code)",
            code=code,
            subject=subject,
            html=html,
        )


def downgrade() -> None:
    """Catalog rows may be referenced by user data, so they are kept."""
    pass
