-- crear el schema
CREATE SCHEMA IF NOT EXISTS seguridad;

--Parametres
INSERT INTO seguridad.pa_parameters (
    id,
    tipo,
    codigo,
    descripcion
)
VALUES (
    3,
    'estado_usuario',
    'BLOQUEADO',
    'Usuario Bloqueado'
),
(
    2,
    'estado_usuario',
    'INACTIVO',
    'Usuario Inactivo'
),
(
    1,
    'estado_usuario',
    'ACTIVO',
    'Usuario Activo'
), (
    4,
    'web_home',
    'https://www.google.com', --ojo landing de la empresa
    'Pagina pricipal landing'
);

-- Tabla de notifiaciones plantillas
DROP TABLE IF EXISTS seguridad.pa_notification_templates;

CREATE TABLE seguridad.pa_notification_templates (
    id SERIAL PRIMARY KEY,
    codigo VARCHAR(100) UNIQUE NOT NULL,
    canal VARCHAR(50) NOT NULL,
    asunto VARCHAR(255) NOT NULL,
    cuerpo_html TEXT NOT NULL,
    activo BOOLEAN DEFAULT TRUE,
    date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    date_modified TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_notification_codigo_canal
ON seguridad.pa_notification_templates(codigo, canal);

INSERT INTO seguridad.pa_notification_templates
(
    codigo,
    canal,
    asunto,
    cuerpo_html,
    activo,
    date_created,
    date_modified
)
VALUES
(
    'VERIFY_EMAIL',
    'EMAIL',
    'Verificación de correo',
    '<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Gracias por registrarte.</p>
            <p>Haz clic en el siguiente enlace:</p>
            <a href="{{link}}">Verificar correo</a>
        </body>
     </html>',
    TRUE,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
),
(
    'RESET_PASSWORD',
    'EMAIL',
    'Recuperación de contraseña',
    '<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Haz clic aquí para restablecer tu contraseña:</p>
            <a href="{{link}}">Recuperar contraseña</a>
            <p>Este enlace expira en 30 minutos.</p>
        </body>
     </html>',
    TRUE,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
),
(
    'WELCOME_USER',
    'EMAIL',
    'Bienvenido a la plataforma',
    '<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu cuenta fue creada exitosamente.</p>
        </body>
     </html>',
    TRUE,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
),
(
    'PASSWORD_CHANGED',
    'EMAIL',
    'Contraseña actualizada',
    '<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu contraseña fue actualizada correctamente.</p>
        </body>
     </html>',
    TRUE,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
),
(
    'ACCOUNT_LOCKED',
    'EMAIL',
    'Cuenta bloqueada',
    '<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu cuenta ha sido bloqueada por seguridad.</p>
        </body>
     </html>',
    TRUE,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
),
(
    'LOGIN_ALERT',
    'EMAIL',
    'Nuevo inicio de sesión detectado',
    '<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Fecha: {{fecha}}</p>
            <p>IP: {{ip}}</p>
        </body>
     </html>',
    TRUE,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
),
(
    'USER_DELETED',
    'EMAIL',
    'Cuenta inactivada',
    '<html>
        <body>
            <h2>Hola {{nombre}}</h2>
            <p>Tu cuenta ha sido inactivada.</p>
        </body>
     </html>',
    TRUE,
    CURRENT_TIMESTAMP,
    CURRENT_TIMESTAMP
);

update plataforma_servicios.seguridad.pa_notification_templates pnt set cuerpo_html = '<html>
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
</html>' where pnt.codigo  = 'VERIFY_EMAIL'


ALTER TABLE seguridad.tbl_users
ALTER COLUMN date_created TYPE TIMESTAMPTZ,
ALTER COLUMN date_modified TYPE TIMESTAMPTZ,
ALTER COLUMN date_verified TYPE TIMESTAMPTZ,
ALTER COLUMN password_reset_expires TYPE TIMESTAMPTZ;

#auditoria e historicos:

DROP TABLE IF EXISTS seguridad.tbl_auditoria;

CREATE TABLE IF NOT EXISTS seguridad.tbl_auditoria (
    id SERIAL PRIMARY KEY,
    modulo VARCHAR(100) NOT NULL,
    accion VARCHAR(100) NOT NULL,
    entidad_id INTEGER NULL,
    usuario_id INTEGER NULL,
    detalle TEXT NULL,
    ip_address VARCHAR(100) NULL,
    request_id VARCHAR(100),
    date_created TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);


DROP TABLE IF EXISTS seguridad.tbl_historico_cambios;

CREATE TABLE seguridad.tbl_historico_cambios (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    modulo VARCHAR(100) NOT NULL,
    tabla VARCHAR(100) NOT NULL,
    registro_id INTEGER NOT NULL,
    accion VARCHAR(100) NOT NULL,
    campos_modificados JSONB NULL,
    datos_anteriores JSONB NULL,
    datos_nuevos JSONB NULL,
    usuario_id INTEGER NULL,
    ip_address VARCHAR(100) NULL,
    request_id VARCHAR(100),
    date_created TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

#unificar auditoria e historico en una sola vista: 
/*
CREATE OR REPLACE VIEW seguridad.vw_trazabilidad_usuario AS

SELECT
    'AUDITORIA' AS tipo,
    usuario_id,
    accion,
    detalle,
    ip_address,
    date_created
FROM seguridad.tbl_auditoria

UNION ALL

SELECT
    'HISTORICO' AS tipo,
    usuario_id,
    accion,
    CAST(datos_nuevos AS TEXT),
    ip_address,
    date_created
FROM seguridad.tbl_historico_cambios;
*/

#tabla de tokens:

CREATE TABLE IF NOT EXISTS seguridad.tbl_tokens (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    usuario_id INTEGER NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    token VARCHAR(255) NOT NULL,
    fecha_expiracion TIMESTAMPTZ NOT NULL,
    usado BOOLEAN DEFAULT FALSE NOT NULL,
    date_created TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    date_used TIMESTAMPTZ NULL,

    CONSTRAINT fk_tokens_usuario
        FOREIGN KEY (usuario_id)
        REFERENCES seguridad.tbl_users(id)
);

ALTER TABLE seguridad.pa_notification_templates
ADD COLUMN created_by VARCHAR(100);

ALTER TABLE seguridad.pa_parameters
ADD COLUMN creator_user VARCHAR(100);


INSERT INTO seguridad.pa_roles_org ("role", "Detalle", creator_user, date_created, date_modified)
VALUES
('SUPER_ADMIN', 'Control total del sistema', 'system', NOW(), NOW()),
('ADMIN', 'Administrador de organización', 'system', NOW(), NOW()),
('MANAGER', 'Gestión y supervisión de procesos', 'system', NOW(), NOW()),
('OPERATOR', 'Ejecuta procesos operativos', 'system', NOW(), NOW()),
('USER', 'Usuario básico del sistema', 'system', NOW(), NOW()),
('VIEWER', 'Solo lectura', 'system', NOW(), NOW()),
('AUDITOR', 'Acceso a logs y auditoría', 'system', NOW(), NOW()),
('SUPPORT', 'Soporte técnico', 'system', NOW(), NOW());


INSERT INTO seguridad.pa_parameters
(id, tipo, codigo, descripcion, creator_user, date_created, date_modified)
values
(nextval('seguridad.pa_parameters_id_seq'::regclass)+3, 'tipo_id', 'NIT', 'Tipos de documento', 'System', NOW(), NOW())
,(nextval('seguridad.pa_parameters_id_seq'::regclass)+4, 'tipo_id', 'CC', 'Tipos de documento', 'System', NOW(), NOW())
,(nextval('seguridad.pa_parameters_id_seq'::regclass)+5, 'tipo_id', 'PA', 'Tipos de documento', 'System', NOW(), NOW())
,(nextval('seguridad.pa_parameters_id_seq'::regclass)+6, 'tipo_id', 'CE', 'Tipos de documento', 'System', NOW(), NOW())

CREATE TABLE seguridad.tbl_client_config (
    id SERIAL PRIMARY KEY,
    organization_id INTEGER UNIQUE,

    session_mode VARCHAR(20) NOT NULL DEFAULT 'MULTI',
    max_sessions INTEGER DEFAULT 3,
	
    user_created VARCHAR(20),
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);