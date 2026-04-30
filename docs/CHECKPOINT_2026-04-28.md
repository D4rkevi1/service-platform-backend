# Checkpoint del backend - 2026-04-28

## Estado actual

Backend FastAPI de `plataforma-servicios` funcionando con PostgreSQL local y servidor activo en:

- Swagger: http://127.0.0.1:8000/docs
- API base: http://127.0.0.1:8000
- PostgreSQL: localhost:5432

## Cambios realizados

### Swagger y autenticacion

- Se agrego esquema `BearerAuth` al OpenAPI.
- Swagger muestra boton `Authorize`.
- Rutas privadas aparecen protegidas con `Authorization: Bearer <token>`.
- Rutas publicas como login, registro, refresh y OAuth quedan sin seguridad obligatoria.

Archivos principales:

- `app/main.py`
- `app/core/public_routes.py`
- `tests/test_openapi_security.py`

### Login y notificaciones

- Login normal sigue funcionando.
- Al login exitoso se envia correo usando template `LOGIN_ALERT`.
- Si el correo falla, el login no se bloquea; se registra warning en logs.

Archivos principales:

- `app/modules/auth/service.py`
- `tests/test_auth_api.py`

### OAuth Google/Microsoft

- Se agregaron endpoints OAuth:
  - `GET /api/v1/auth/oauth/{provider}/url`
  - `POST /api/v1/auth/oauth/{provider}/callback`
  - `GET /api/v1/auth/oauth/{provider}/callback`
- Providers soportados:
  - `google`
  - `microsoft`
- Se genera `state` firmado con JWT.
- Si el usuario OAuth no existe, se crea automaticamente.
- Si existe y no esta verificado, se marca como verificado.

Variables requeridas en `.env`:

```env
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
MICROSOFT_CLIENT_ID=
MICROSOFT_CLIENT_SECRET=
MICROSOFT_TENANT_ID=common
```

### Organizaciones

- `tax_id` se cambio de entero a texto.
- `phone` se cambio de entero a texto.
- Se aplico migracion manual en PostgreSQL:

```sql
ALTER TABLE seguridad.tbl_organizations
ALTER COLUMN tax_id TYPE VARCHAR(50) USING tax_id::VARCHAR;

ALTER TABLE seguridad.tbl_organizations
ALTER COLUMN phone TYPE VARCHAR(20) USING phone::VARCHAR;
```

- Se agrego prueba para crear organizacion con NIT grande.

Archivos principales:

- `app/modules/organizations/model.py`
- `app/modules/organizations/schema.py`
- `app/modules/organizations/routes.py`
- `app/modules/organizations/service.py`
- `tests/test_organizations_api.py`

### Pruebas

Estado validado:

- `pytest -q`: 28 passed en el checkpoint inicial
- `compileall`: OK
- `flake8` en archivos modificados: OK

Pendiente:

- `flake8` global sigue fallando por deuda previa en modulos antiguos.
- `bandit` reporto hallazgos LOW, principalmente falsos positivos por strings como `JWT`, `bearer` y URLs OAuth.

## Riesgos conocidos

- `.env` contiene secretos reales. Deben rotarse y reemplazarse por `.env.example`.
- No hay Alembic; las migraciones aun son manuales.
- Tests dependen de PostgreSQL local.
- Rate limit esta en memoria.
- OAuth aun no usa PKCE.
- Falta autorizacion por roles/permisos.
- Hay encoding roto en algunos mensajes/comentarios.

## Correcciones posteriores al checkpoint inicial

- Se agrego endpoint publico `GET /health`.
- `GET /health` valida conectividad basica a PostgreSQL.
- Auditoria e historico ahora registran warning si falla escritura, sin tumbar el request principal.
- Swagger deja `/health` como ruta publica.
- Se agregaron tests para health y auditoria resiliente.
- Se instalo y configuro Alembic.
- Se creo baseline vacio para marcar el schema actual sin modificar tablas.
- Se creo migracion formal para `tbl_organizations.tax_id` y `phone` como texto.
- La base quedo marcada en Alembic como `d927dc24bec3 (head)`.
- Los tests ahora usan transaccion por test y rollback al finalizar.
- Se agrego prueba explicita para confirmar aislamiento de datos entre tests.
- `flake8` global queda limpio.
- Se agregaron pruebas de organizaciones para get, update, duplicados y no encontrado.
- Se agregaron pruebas OAuth para provider no soportado, configuracion faltante y state invalido.
- Se agrego dependencia reusable `require_organization_roles`.
- Se protegieron endpoints sensibles de usuarios de organizacion y configuracion por roles.
- Se agrego Dockerfile.
- Docker Compose ahora incluye backend, PostgreSQL y healthchecks.
- CI queda configurado con PostgreSQL, pytest con cobertura, flake8 y bandit medio/alto.
- OAuth usa PKCE con `code_verifier`, `code_challenge` y S256.
- Cobertura medida: 74%.
- Se agrego indice para tokens activos/expirados y migracion Alembic correspondiente.
- Se agrego limpieza de tokens expirados desde repositorio.
- Se agregaron pruebas para envio de notificaciones: autenticacion, multiples destinatarios, auditoria y limite de adjuntos.
- Validacion actual: `pytest -q` con 34 passed.
- Cobertura actual medida: 76%.
- `flake8` global sobre `app`, `tests` y `migrations`: OK.
- `bandit -r app -ll`: 0 hallazgos.
- Refresh token ya reconstruye la organizacion primaria real del usuario.
- Refresh token bloquea cuentas inactivas o no verificadas.
- Validacion en rama `feature/authentication`: `pytest -q` con 36 passed.
- Cobertura actual medida en rama `feature/authentication`: 77%.
- Se separo la logica de hash, JWT y refresh token a `app/modules/auth/token_service.py`.
- Se agregaron pruebas directas para `token_service`.
- Validacion actual: `pytest -q` con 39 passed.
- Se separo la logica OAuth a `app/modules/auth/oauth_service.py`.
- `app/modules/auth/service.py` bajo de 848 a 558 lineas.
- Validacion actual tras refactor OAuth: `pytest -q` con 39 passed, cobertura 77%, `bandit` 0 hallazgos.
- Se limpio encoding roto en codigo fuente y documentacion.
- Se reordeno `app/main.py` sin cambiar rutas ni middlewares.
- Se normalizaron comentarios y mensajes de `app/core/middleware.py`.
- Validacion actual tras limpieza de encoding: `pytest -q` con 39 passed, cobertura 77%, `bandit` 0 hallazgos.
- Se agregaron pruebas de usuarios para email duplicado, update, not found, forgot-password generico, resend verification y reset exitoso.
- Se corrigio `POST /api/v1/users/resend-verification` como ruta publica.
- Cobertura global subio a 81%.
- `app/modules/users/service.py` subio a 62% de cobertura.
- Validacion actual: `pytest -q` con 46 passed, `flake8` OK y `bandit` 0 hallazgos.
- Se agregaron pruebas de membresias de organizacion: agregar, duplicado, remover, listar activas y error 404.
- Se corrigio auditoria en baja de membresia para enviar diccionarios serializables, no objetos SQLAlchemy.
- `app/modules/organization_users/service.py` subio a 85% de cobertura.
- Cobertura global subio a 84%.
- Validacion actual: `pytest -q` con 51 passed, `flake8` OK y `bandit` 0 hallazgos.
- Se agregaron pruebas para configuracion de organizacion: default, update LIMITED, validacion y permisos VIEWER.
- `app/modules/organizations/config` quedo en 100% de cobertura.
- Cobertura global subio a 85%.
- Validacion actual: `pytest -q` con 55 passed, `flake8` OK y `bandit` 0 hallazgos.
- Se agrego soporte de rate limit con Redis configurable por `RATE_LIMIT_BACKEND=redis`.
- Docker Compose ahora incluye servicio `redis` y healthcheck.
- Se agrego fallback a memoria si Redis no esta disponible.
- Se agregaron logs estructurados JSON con `LOG_FORMAT=json`.
- Se documentaron flujos operativos de Redis, logs y variables de entorno.
- Se agregaron pruebas para logs estructurados y rate limit con fallback.
- Validacion anterior: `pytest -q` con 59 passed, cobertura 84%, `flake8` OK y `bandit` 0 hallazgos.
- Se agrego `is_platform_owner` en organizaciones para marcar a Blackadia como organizacion interna de plataforma.
- Se agrego migracion Alembic `6b7d2f4a9c10_add_platform_owner_flag.py`.
- `POST /api/v1/organizations/` ahora requiere membresia activa en Blackadia con rol `SUPER_ADMIN` o `COMERCIAL`.
- `PUT /api/v1/organizations/{tax_id}` ahora requiere membresia activa en Blackadia con rol `SUPER_ADMIN` o `OPERACIONES`.
- La membresia de Blackadia no contamina la organizacion primaria del JWT.
- Validacion actual: `pytest -q` con 61 passed, cobertura 85%, `flake8` OK y `bandit` 0 hallazgos.

## Ranking actual

Ranking estimado: 9.0/10

Meta siguiente: 9/10
