# Configuracion de desarrollo

Este documento resume como esta quedando configurado el backend y que debes tener presente para trabajar, probar y subir el proyecto a GitHub privado.

## Servicios locales

- Backend FastAPI: `http://127.0.0.1:8000`
- Frontend SigthSocial: `http://localhost:9003`
- Swagger: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`
- PostgreSQL: `localhost:5432`
- Redis: `localhost:6379`

Solo usamos un servidor backend: `8000`.

## Variables de entorno

El archivo real `.env` no debe subirse a GitHub. Esta ignorado por `.gitignore`.

Usa `.env.example` como plantilla:

```env
POSTGRES_DB=plataforma_servicios
POSTGRES_USER=plataforma_user
POSTGRES_PASSWORD=change_me
POSTGRES_PORT=5432
POSTGRES_HOST=localhost

EMAIL_USERNAME=change_me@example.com
EMAIL_PASSWORD=change_me
EMAIL_SERVER=smtp.gmail.com
EMAIL_PORT=587
EMAIL_FROM=change_me@example.com

APP_BASE_URL=http://localhost:8000
APP_FRONTEND_URL=http://localhost:3000
API_PREFIX=/api/v1
AUTO_CREATE_TABLES=true
ACCESS_TOKEN_EXPIRE_MINUTES=60

SECRET_KEY=change_me_use_a_long_random_secret

GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
MICROSOFT_CLIENT_ID=
MICROSOFT_CLIENT_SECRET=
MICROSOFT_TENANT_ID=common

REDIS_URL=redis://localhost:6379/0
RATE_LIMIT_BACKEND=memory

LOG_FORMAT=text
LOG_LEVEL=INFO
```

## Frontend SigthSocial

El frontend Next.js se encuentra en:

```text
backend/SigthSocial/sightsocial
```

Comandos principales:

```bash
npm install
npm run dev
npm run typecheck
npm run build
```

Variable esperada:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
```

El backend debe permitir CORS desde:

```text
http://localhost:9003
```

## IA para SigthSocial

El frontend no debe llamar Gemini directamente.

Flujo actual:

```text
Next.js
  -> POST /api/v1/ai/recognize
  -> plataforma-servicios
  -> fallback local / proveedor IA futuro
```

Endpoint:

```http
POST /api/v1/ai/recognize
```

Este endpoint requiere JWT y queda auditado. Actualmente responde fallback local porque la cuota de Gemini estaba agotada o en cero durante las pruebas.

## Autenticacion

El backend usa JWT Bearer.

Flujo normal:

1. Crear usuario en `POST /api/v1/users/`.
2. Confirmar correo o marcar usuario como verificado.
3. Login en `POST /api/v1/auth/login`.
4. Copiar `access_token`.
5. En Swagger usar `Authorize`.

Swagger envia:

```http
Authorization: Bearer <access_token>
```

El refresh token rota de forma segura:

- Marca el refresh token anterior como usado.
- Genera un access token nuevo.
- Genera un refresh token nuevo.
- Conserva la organizacion primaria real del usuario en el claim `org`.
- Rechaza refresh si el usuario esta inactivo o no verificado.

La logica de tokens vive en:

- `app/modules/auth/token_service.py`

Ese modulo concentra:

- Hash SHA-256 de tokens persistentes.
- Creacion de refresh token persistido como hash.
- Creacion de JWT access token.

## Roles y permisos

Se agrego una dependencia reusable para permisos por organizacion:

```python
require_organization_roles("ADMIN", "MANAGER")
```

La validacion usa:

- `request.state.usuario_id`, cargado desde el JWT.
- `organization_id`, recibido por path.
- `tbl_organization_users`, para confirmar membresia activa.
- `pa_roles_org`, para validar el nombre del rol.

`SUPER_ADMIN` tiene acceso automatico cuando existe como rol activo en la organizacion.

Endpoints protegidos por rol:

- `GET /api/v1/organizations/{organization_id}/users`
- `POST /api/v1/organizations/{organization_id}/users`
- `DELETE /api/v1/organizations/{organization_id}/users/{user_id}`
- `GET /api/v1/organizations/{organization_id}/config`
- `PATCH /api/v1/organizations/{organization_id}/config`

## Blackadia como organizacion de plataforma

Para evitar que cualquier usuario autenticado cree empresas, se agrego una regla global controlada desde la organizacion interna Blackadia.

Esta configuracion no se hace desde Swagger ni desde el flujo normal de usuarios. Es un paso administrativo inicial que se debe hacer por debajo, directamente en base de datos o mediante una migracion/seed controlado:

1. Crear o identificar la organizacion owner de la plataforma: Blackadia.
2. Marcar esa organizacion con `is_platform_owner=true`.
3. Crear o identificar el usuario interno que sera super usuario de plataforma.
4. Asociar ese usuario a Blackadia en `tbl_organization_users`.
5. Asignarle el rol `SUPER_ADMIN`.

Sin esos pasos, el backend protege correctamente la creacion de organizaciones y respondera `403 Platform membership required`.

Reglas actuales:

- Blackadia debe existir en `seguridad.tbl_organizations` con `is_platform_owner=true`.
- Solo miembros activos de Blackadia pueden tener permisos de plataforma.
- `SUPER_ADMIN` en una empresa cliente no sirve como permiso global.
- Crear organizacion requiere rol Blackadia `SUPER_ADMIN` o `COMERCIAL`.
- Actualizar organizacion requiere rol Blackadia `SUPER_ADMIN` o `OPERACIONES`.
- Blackadia no se toma como organizacion primaria del JWT del usuario.

Configuracion manual de desarrollo para crear/marcar Blackadia:

```sql
INSERT INTO seguridad.tbl_organizations (
    business_name,
    type_id,
    tax_id,
    admin_email,
    phone,
    address,
    is_active,
    is_platform_owner,
    date_created,
    date_modified
)
SELECT
    'Blackadia',
    1,
    'BLACKADIA',
    'admin@blackadia.local',
    '3000000000',
    'Platform owner',
    true,
    true,
    NOW(),
    NOW()
WHERE NOT EXISTS (
    SELECT 1
    FROM seguridad.tbl_organizations
    WHERE tax_id = 'BLACKADIA'
       OR is_platform_owner = true
);

UPDATE seguridad.tbl_organizations
SET is_platform_owner = true
WHERE tax_id = 'BLACKADIA'
   OR business_name ILIKE 'Blackadia';
```

Configuracion manual para dar permiso al super usuario interno:

```sql

INSERT INTO seguridad.tbl_organization_users (
    organization_id,
    user_id,
    role,
    is_active,
    date_created,
    date_modified
)
SELECT o.id, u.id, r.id, true, NOW(), NOW()
FROM seguridad.tbl_organizations o,
     seguridad.tbl_users u,
     seguridad.pa_roles_org r
WHERE o.is_platform_owner = true
  AND u.correo = 'tu_correo@example.com'
  AND r.role = 'SUPER_ADMIN'
  AND NOT EXISTS (
      SELECT 1
      FROM seguridad.tbl_organization_users ou
      WHERE ou.organization_id = o.id
        AND ou.user_id = u.id
  );
```

Reemplaza `tu_correo@example.com` por el correo del usuario interno que debe administrar la plataforma.

## OAuth Google y Microsoft

Providers soportados:

- `google`
- `microsoft`

Endpoints:

- `GET /api/v1/auth/oauth/{provider}/url`
- `POST /api/v1/auth/oauth/{provider}/callback`
- `GET /api/v1/auth/oauth/{provider}/callback`

Para usarlos necesitas configurar las credenciales OAuth en `.env`.

El flujo OAuth usa PKCE:

- El endpoint de URL devuelve `code_verifier`.
- La URL incluye `code_challenge` y `code_challenge_method=S256`.
- El frontend debe guardar temporalmente `code_verifier`.
- En el callback debe enviar `code_verifier` junto con `code` y `state`.

La logica OAuth vive en:

- `app/modules/auth/oauth_service.py`

Ese modulo concentra:

- Providers soportados.
- Generacion y validacion de `state`.
- PKCE.
- Intercambio de `code` por access token del provider.
- Carga de perfil OAuth.
- Creacion/verificacion automatica del usuario OAuth.

## Correos

El correo de login exitoso usa el template:

```text
LOGIN_ALERT
```

Variables usadas:

- `{{nombre}}`
- `{{fecha}}`
- `{{ip}}`
- `{{provider}}` opcional

Si SMTP falla durante un login exitoso, el login no se bloquea. Se registra un warning en logs.

## Migraciones

Alembic ya esta configurado.

Comandos utiles:

```powershell
.\venv\Scripts\alembic.exe current
.\venv\Scripts\alembic.exe history
.\venv\Scripts\alembic.exe revision --autogenerate -m "descripcion"
.\venv\Scripts\alembic.exe upgrade head
```

Estado actual:

```text
6b7d2f4a9c10 (head)
```

Migraciones creadas:

- `8f0acf3320d4_baseline_current_schema.py`: baseline vacio del schema actual.
- `d927dc24bec3_organizations_tax_id_phone_as_text.py`: `tax_id` y `phone` como texto.
- `1f16c7a65e15_add_token_indexes.py`: indices para busquedas/limpieza de tokens.
- `6b7d2f4a9c10_add_platform_owner_flag.py`: bandera `is_platform_owner` para Blackadia.

## Pruebas

Comandos:

```powershell
.\venv\Scripts\pytest.exe -q
.\venv\Scripts\python.exe -m compileall -q app tests migrations
.\venv\Scripts\flake8.exe --jobs=1 app tests migrations
```

El lint global queda limpio con `flake8` sobre app, tests y migraciones.

Los tests usan una transaccion por test y hacen rollback al finalizar. Esto evita que usuarios, tokens, organizaciones y auditorias creadas durante pruebas queden persistidas en la base local.

Archivo principal:

- `tests/conftest.py`

La cobertura actual se mide con:

```powershell
.\venv\Scripts\pytest.exe --cov=app --cov-report=term-missing -q
```

Resultado anterior aproximado: 74%.

Resultado actual en rama `feature/authentication`:

```text
61 passed
85% coverage
flake8 OK
bandit 0 hallazgos
```

## Docker

Docker Compose incluye:

- `postgres`
- `api`
- `redis`
- healthcheck de PostgreSQL con `pg_isready`
- healthcheck de Redis con `redis-cli ping`
- healthcheck del backend contra `/health`

Comandos:

```powershell
docker compose up --build
docker compose down
```

Advertencia: no compartas la salida de `docker compose config`, porque puede expandir y mostrar variables sensibles del `.env`.

## Rate limit con Redis

El rate limit puede usar memoria local o Redis:

```env
RATE_LIMIT_BACKEND=memory
```

Para produccion con Docker Compose:

```env
RATE_LIMIT_BACKEND=redis
REDIS_URL=redis://redis:6379/0
```

Si Redis no esta disponible, el middleware registra un warning y vuelve a memoria para no tumbar la API.

## Logs estructurados

El backend soporta logs en texto o JSON:

```env
LOG_FORMAT=text
LOG_LEVEL=INFO
```

Para produccion:

```env
LOG_FORMAT=json
LOG_LEVEL=INFO
```

Los logs se escriben en consola y en:

```text
logs/app.log
```

## CI

GitHub Actions corre:

- PostgreSQL 16 como servicio.
- `pytest --cov`
- `flake8`
- `bandit` para severidad media/alta.

Archivo:

- `.github/workflows/ci.yml`

## Git

Git esta instalado.

Si PowerShell no reconoce `git`, cierra y abre PowerShell. Tambien puedes usar:

```powershell
& "C:\Program Files\Git\cmd\git.exe" status
```

Antes de hacer commit verifica que `.env` no aparezca como agregado.

Comandos recomendados:

```powershell
git status --short --ignored
git add .
git status --short
git commit -m "checkpoint backend health alembic audit"
```

## Pendientes importantes

- Rotar secretos reales.
- Rotar secretos reales antes de produccion.
- Confirmar CI verde en GitHub.
- Ejecutar pruebas manuales finales en Swagger.
