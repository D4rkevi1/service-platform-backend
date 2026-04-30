# Documentacion tecnica del backend

## 1. Objetivo del proyecto

`plataforma-servicios` es un backend construido con FastAPI para administrar usuarios, autenticacion, organizaciones, membresias, configuracion por cliente, notificaciones por correo, auditoria y control de sesiones.

El objetivo tecnico es tener una API modular, testeable y preparada para desarrollo avanzado, con una ruta clara hacia produccion usando Docker, PostgreSQL, Redis, Alembic, CI, pruebas automatizadas, lint y analisis de seguridad.

Estado actual validado:

```text
pytest: 61 passed
coverage: 85%
flake8: OK
bandit: 0 hallazgos
ranking tecnico: 9/10
```

## 2. Arquitectura general

La aplicacion sigue una arquitectura modular por dominio:

- `routes.py`: define endpoints HTTP.
- `schema.py`: define contratos Pydantic de entrada/salida.
- `service.py`: contiene reglas de negocio.
- `repository.py`: encapsula consultas SQLAlchemy.
- `model.py`: define tablas SQLAlchemy.

Los componentes transversales viven en `app/core`.

```mermaid
flowchart TD
    Client[Cliente / Swagger / Frontend] --> API[FastAPI app]
    API --> CORS[CORSMiddleware]
    CORS --> RateLimit[RateLimitMiddleware]
    RateLimit --> Redis[(Redis opcional)]
    RateLimit --> Auth[AuthMiddleware JWT]
    Auth --> Audit[AuditMiddleware]
    Audit --> Router[API Router /api/v1]

    Router --> AuthModule[Auth module]
    Router --> UsersModule[Users module]
    Router --> OrgModule[Organizations module]
    Router --> OrgUsersModule[Organization Users module]
    Router --> ConfigModule[Organization Config module]
    Router --> NotifModule[Notifications module]

    AuthModule --> Services[Services]
    UsersModule --> Services
    OrgModule --> Services
    OrgUsersModule --> Services
    ConfigModule --> Services
    NotifModule --> Services

    Services --> Repositories[Repositories]
    Repositories --> DB[(PostgreSQL)]
    Services --> Email[SMTP Email]
    Services --> AuditService[Audit service]
    AuditService --> DB
```

## 3. Estructura de carpetas

```text
app/
  main.py
  core/
    database.py
    dependencies.py
    exception_handlers.py
    logging_config.py
    middleware.py
    public_routes.py
    settings.py
    utils.py
  modules/
    auditoria/
    auth/
    notificaciones/
    organizations/
      config/
    organization_users/
    ai_recognition/
    token/
    users/

migrations/
  env.py
  versions/

tests/
  conftest.py
  test_*.py

docs/
  CHECKPOINT_2026-04-28.md
  CONFIGURACION_DESARROLLO.md
  ROADMAP_9_DE_10.md
  DOCUMENTACION_TECNICA_BACKEND.md

.github/workflows/
  ci.yml
```

## 4. Tecnologias usadas

- Python 3.14
- FastAPI
- Uvicorn
- SQLAlchemy
- PostgreSQL 16
- Alembic
- Pydantic v2
- Pydantic Settings
- PyJWT
- Passlib
- Requests
- Redis
- Docker
- Docker Compose
- Pytest

## Modulo AI Recognition

El modulo `ai_recognition` centraliza las solicitudes de reconocimiento inteligente usadas por SigthSocial.

Documento especifico:

```text
docs/MODULO_AI_RECOGNITION.md
```

Ruta principal:

```http
POST /api/v1/ai/recognize
```

Autenticacion:

```http
Authorization: Bearer <access_token>
```

Payload:

```json
{
  "mode": "environment",
  "photo_source": "data:image/jpeg;base64,...",
  "language_code": "es-CO"
}
```

Modos soportados:

- `environment`: reconocimiento/descripion del entorno.
- `people`: identificacion de personas.
- `objects`: deteccion de objetos.

Respuesta:

```json
{
  "mode": "environment",
  "provider": "plataforma-servicios",
  "model": "fallback-local",
  "status": "ok",
  "result_text": "Modo demo activo...",
  "items": ["imagen_recibida", "entorno_pendiente_ia"],
  "fallback": true,
  "error": null
}
```

Estado actual:

- El endpoint esta protegido por JWT.
- Registra auditoria mediante `audit_service._registrar_trazabilidad`.
- Registra logs con el tamano de la imagen, no con la imagen completa.
- Responde en modo fallback local.
- No consume Gemini directamente todavia.

Motivo del fallback:

Durante las pruebas, Gemini respondio `429 Too Many Requests` porque la cuota del modelo `gemini-2.0-flash` estaba en cero. Para evitar que el frontend se caiga por un proveedor externo, la IA se movio al backend y se dejo una respuesta controlada.

Ruta de implementacion futura:

```text
routes.py
  -> service.py
  -> provider adapter
  -> Gemini Flash-Lite / Gemini Flash / otro proveedor
```

Controles recomendados:

- Limite diario por usuario.
- Limite de imagenes por usuario.
- Cache de respuestas.
- Registro de modelo usado.
- Registro de costo estimado.
- Registro de errores del proveedor.
- pytest-cov
- Flake8
- Bandit
- GitHub Actions

## 5. Modulos implementados

### Auth

Ubicacion:

```text
app/modules/auth/
```

Responsabilidades:

- Login con email/password.
- JWT access token.
- Refresh token con rotacion.
- Logout.
- OAuth con Google y Microsoft.
- PKCE para OAuth.
- Email de login exitoso.
- Politicas de sesion por organizacion.

Archivos principales:

- `routes.py`
- `service.py`
- `oauth_service.py`
- `token_service.py`
- `schema.py`

### Users

Ubicacion:

```text
app/modules/users/
```

Responsabilidades:

- Registro de usuario.
- Confirmacion de correo.
- Recuperacion de password.
- Reset password.
- Reenvio de verificacion.
- Actualizacion de usuario.
- Desactivacion de usuario.
- Foto de perfil.

### Organizations

Ubicacion:

```text
app/modules/organizations/
```

Responsabilidades:

- Crear organizaciones.
- Consultar por `tax_id`.
- Actualizar organizacion.
- Manejar datos tributarios y administrativos.
- Restringir creacion/actualizacion a usuarios internos de Blackadia.

### Organization Users

Ubicacion:

```text
app/modules/organization_users/
```

Responsabilidades:

- Membresias usuario-organizacion.
- Roles por organizacion.
- Alta y baja logica de usuarios en organizaciones.
- Validacion de permisos por rol.

### Organization Config

Ubicacion:

```text
app/modules/organizations/config/
```

Responsabilidades:

- Configuracion por organizacion.
- Politicas de sesion:
  - `MULTI`
  - `SINGLE`
  - `LIMITED`
- `max_sessions`.

### Notifications

Ubicacion:

```text
app/modules/notificaciones/
```

Responsabilidades:

- Envio de correos.
- Templates HTML desde base de datos.
- Adjuntos.
- Limite de archivos.
- Auditoria de envio.

### Auditoria

Ubicacion:

```text
app/modules/auditoria/
```

Responsabilidades:

- Registro de eventos.
- Historico de cambios.
- Trazabilidad por request.
- Escritura tolerante a fallos.

### Token

Ubicacion:

```text
app/modules/token/
```

Responsabilidades:

- Persistencia de tokens.
- Busqueda de tokens activos.
- Revocacion.
- Marcado como usado.
- Limpieza de expirados.

## 6. Endpoints disponibles

### Health

```text
GET /
GET /health
```

### Auth

```text
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET  /api/v1/auth/oauth/{provider}/url
POST /api/v1/auth/oauth/{provider}/callback
GET  /api/v1/auth/oauth/{provider}/callback
```

### Users

```text
GET    /api/v1/users/
POST   /api/v1/users/
GET    /api/v1/users/{user_id}
PUT    /api/v1/users/{user_id}
DELETE /api/v1/users/{user_id}
POST   /api/v1/users/forgot-password
POST   /api/v1/users/reset-password
GET    /api/v1/users/confirm-email
POST   /api/v1/users/resend-verification
POST   /api/v1/users/{user_id}/profile-photo
DELETE /api/v1/users/{user_id}/profile-photo
```

### Organizations

```text
POST /api/v1/organizations/
GET  /api/v1/organizations/{tax_id}
PUT  /api/v1/organizations/{tax_id}
```

### Organization Users

```text
POST   /api/v1/organizations/{organization_id}/users
GET    /api/v1/organizations/{organization_id}/users
DELETE /api/v1/organizations/{organization_id}/users/{user_id}
```

### Organization Config

```text
GET   /api/v1/organizations/{organization_id}/config
PATCH /api/v1/organizations/{organization_id}/config
```

### Notifications

```text
POST /api/v1/notifications/send-email
```

## 7. Modelos de base de datos

Schema principal:

```text
seguridad
```

Tablas/modelos:

| Modelo | Tabla | Proposito |
| --- | --- | --- |
| `User` | `tbl_users` | Usuarios del sistema |
| `Parameter` | `pa_parameters` | Parametros generales |
| `Parameter_type_id` | `pa_tipos_documento` | Tipos de documento |
| `Token` | `tbl_tokens` | Tokens de verificacion, reset y refresh |
| `Organization` | `tbl_organizations` | Organizaciones/clientes |
| `OrganizationUser` | `tbl_organization_users` | Membresias usuario-organizacion |
| `OrganizationRole` | `pa_roles_org` | Roles por organizacion |
| `ClientConfig` | `tbl_client_config` | Configuracion de sesiones |
| `NotificationTemplate` | `pa_notification_templates` | Templates de email |
| `Auditoria` | `tbl_auditoria` | Eventos de auditoria |
| `HistoricoCambios` | `tbl_historico_cambios` | Historico de cambios |

Relaciones principales:

```mermaid
erDiagram
    tbl_users ||--o{ tbl_tokens : owns
    tbl_users ||--o{ tbl_organization_users : member
    tbl_organizations ||--o{ tbl_organization_users : contains
    pa_roles_org ||--o{ tbl_organization_users : assigns
    tbl_organizations ||--|| tbl_client_config : configures
    pa_parameters ||--o{ tbl_users : status
    pa_tipos_documento ||--o{ tbl_organizations : document_type
```

Campo especial de plataforma:

- `tbl_organizations.is_platform_owner`: marca la organizacion interna dueña de la plataforma. En desarrollo debe existir una organizacion Blackadia con este campo en `true`.

## 8. Alembic

Alembic esta configurado para migraciones versionadas.

Archivos:

```text
alembic.ini
migrations/env.py
migrations/versions/
```

Migraciones actuales:

```text
8f0acf3320d4_baseline_current_schema.py
d927dc24bec3_organizations_tax_id_phone_as_text.py
1f16c7a65e15_add_token_indexes.py
6b7d2f4a9c10_add_platform_owner_flag.py
```

Estado esperado:

```text
6b7d2f4a9c10 (head)
```

Comandos:

```powershell
.\venv\Scripts\alembic.exe current
.\venv\Scripts\alembic.exe history
.\venv\Scripts\alembic.exe revision --autogenerate -m "descripcion"
.\venv\Scripts\alembic.exe upgrade head
```

En desarrollo `AUTO_CREATE_TABLES=true` permite crear/verificar tablas automaticamente. Para produccion se recomienda `AUTO_CREATE_TABLES=false` y usar solo Alembic.

## 9. Redis

Redis se usa para rate limit distribuido cuando:

```env
RATE_LIMIT_BACKEND=redis
REDIS_URL=redis://redis:6379/0
```

En desarrollo puede usarse memoria:

```env
RATE_LIMIT_BACKEND=memory
```

El middleware tiene fallback: si Redis no esta disponible, registra warning y vuelve a memoria para no tumbar la API.

Docker Compose incluye:

```text
redis:7-alpine
```

## 10. Middleware

Middlewares activos:

- `CORSMiddleware`
- `RateLimitMiddleware`
- `AuthMiddleware`
- `AuditMiddleware`

Flujo de request:

```mermaid
sequenceDiagram
    participant C as Cliente
    participant API as FastAPI
    participant RL as RateLimitMiddleware
    participant R as Redis/Memoria
    participant A as AuthMiddleware
    participant AU as AuditMiddleware
    participant RT as Router
    participant S as Service
    participant DB as PostgreSQL

    C->>API: HTTP Request
    API->>RL: Validar limite
    RL->>R: Incrementar contador
    R-->>RL: Permitido/Bloqueado
    RL->>A: Continuar
    A->>A: Validar JWT o ruta publica
    A->>AU: Continuar
    AU->>AU: Generar request_id
    AU->>RT: Enrutar endpoint
    RT->>S: Ejecutar caso de uso
    S->>DB: Consultar/Persistir
    DB-->>S: Resultado
    S-->>RT: Respuesta
    RT-->>AU: Response
    AU->>DB: Registrar auditoria
    AU-->>C: HTTP Response + X-Request-ID
```

## 11. Configuracion `.env`

Variables base:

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

Para Docker Compose, la API sobrescribe:

```env
POSTGRES_HOST=postgres
REDIS_URL=redis://redis:6379/0
RATE_LIMIT_BACKEND=redis
LOG_FORMAT=json
```

## 12. Docker y Docker Compose

Servicios:

```text
postgres
redis
api
```

Diagrama de despliegue:

```mermaid
flowchart LR
    Dev[Desarrollador] --> Compose[Docker Compose]
    Compose --> API[api: FastAPI/Uvicorn]
    Compose --> PG[postgres:16]
    Compose --> RD[redis:7-alpine]

    API --> PG
    API --> RD
    API --> Health[/GET /health/]

    Browser[Navegador] --> Swagger[localhost:8000/docs]
    Swagger --> API
```

Comandos:

```powershell
docker compose up --build
docker compose up -d --build
docker compose down
```

Estado observado en Docker:

- Redis healthy.
- PostgreSQL healthy.
- API en `http://localhost:8000`.
- `/health` responde `200`.
- `RATE_LIMIT_REDIS_ENABLED`.
- Logs JSON activos.

## 13. Pruebas con pytest

Estado actual:

```text
61 passed
85% coverage
```

Comandos:

```powershell
.\venv\Scripts\pytest.exe -q
.\venv\Scripts\pytest.exe --cov=app --cov-report=term-missing -q
```

La suite cubre:

- Auth login/refresh/logout.
- OAuth Google.
- Token service.
- Users.
- Organizations.
- Organization users.
- Organization config.
- Notifications.
- Health.
- OpenAPI security.
- Audit resiliency.
- Token repository.
- Operational features: JSON logs y rate limit.

## 14. Flake8

Comando:

```powershell
.\venv\Scripts\flake8.exe --jobs=1 app tests migrations
```

Estado:

```text
OK
```

## 15. Bandit

Comando:

```powershell
.\venv\Scripts\bandit.exe -r app -ll -f json -o bandit-report.json
```

Estado:

```text
0 hallazgos
```

## 16. Flujos principales

### Login

```mermaid
flowchart TD
    A[POST /auth/login] --> B[Buscar usuario por email]
    B --> C{Credenciales validas?}
    C -- No --> D[Auditar LOGIN_FAILED]
    D --> E[401]
    C -- Si --> F{Usuario activo y verificado?}
    F -- No --> G[403]
    F -- Si --> H[Obtener organizacion primaria]
    H --> I[Aplicar politica de sesiones]
    I --> J[Crear JWT access token]
    J --> K[Crear refresh token persistente]
    K --> L[Auditar LOGIN_SUCCESS]
    L --> M[Enviar LOGIN_ALERT]
    M --> N[Responder tokens + usuario]
```

### Refresh token

```mermaid
flowchart TD
    A[POST /auth/refresh] --> B[Hash refresh token]
    B --> C[Buscar token activo]
    C --> D{Token valido?}
    D -- No --> E[401]
    D -- Si --> F[Validar usuario activo/verificado]
    F --> G[Obtener organizacion primaria]
    G --> H[Marcar refresh token anterior usado]
    H --> I[Crear nuevo access token]
    I --> J[Crear nuevo refresh token]
    J --> K[Auditar REFRESH_TOKEN]
    K --> L[Responder tokens]
```

### OAuth

```mermaid
flowchart TD
    A[GET /auth/oauth/provider/url] --> B[Validar provider]
    B --> C[Crear state JWT]
    C --> D[Crear PKCE verifier/challenge]
    D --> E[Retornar authorization_url]
    E --> F[Proveedor OAuth]
    F --> G[Callback con code/state]
    G --> H[Validar state]
    H --> I[Intercambiar code por access token]
    I --> J[Obtener perfil]
    J --> K[Crear o verificar usuario]
    K --> L[Crear sesion interna]
```

### Reset password

```mermaid
flowchart TD
    A[POST /users/forgot-password] --> B[Buscar usuario]
    B --> C{Existe?}
    C -- No --> D[Respuesta generica]
    C -- Si --> E[Crear token RESET_PASSWORD]
    E --> F[Enviar correo]
    F --> G[Respuesta generica]
    G --> H[POST /users/reset-password]
    H --> I[Validar token activo]
    I --> J[Actualizar password_hash]
    J --> K[Marcar token usado]
    K --> L[Auditar PASSWORD_RESET]
```

## 17. Seguridad implementada

- JWT Bearer.
- Claims:
  - `sub`
  - `org`
  - `exp`
  - `iat`
  - `type`
  - `iss`
- Refresh token con rotacion.
- Refresh token persistido como hash.
- OAuth con PKCE.
- Rate limit por ruta sensible.
- Roles por organizacion.
- Roles internos de plataforma limitados a la organizacion Blackadia.
- Auditoria de operaciones.
- Respuestas genericas en recovery para evitar enumeracion de correos.
- Bandit sin hallazgos medios/altos.

## 18. Pendientes y recomendaciones

### Modelo Blackadia

Para evitar que cualquier usuario logueado pueda crear organizaciones, se agrego un modelo de control interno:

- Blackadia debe existir como organizacion con `is_platform_owner=true`.
- Los roles globales de plataforma solo son validos si el usuario pertenece activamente a Blackadia.
- `SUPER_ADMIN` de una organizacion cliente no da permisos de plataforma.
- `POST /api/v1/organizations/` requiere rol Blackadia `SUPER_ADMIN` o `COMERCIAL`.
- `PUT /api/v1/organizations/{tax_id}` requiere rol Blackadia `SUPER_ADMIN` o `OPERACIONES`.
- La membresia de Blackadia no se usa como organizacion primaria del JWT; el claim `org` sigue apuntando a una organizacion cliente real cuando exista.

Punto operativo importante:

La empresa owner de plataforma y su super usuario inicial se deben preparar por debajo, antes de operar el sistema. No se crean desde Swagger como una organizacion normal, porque precisamente la API ya protege la creacion de organizaciones. El orden correcto es:

1. Crear o identificar la organizacion Blackadia.
2. Marcar Blackadia con `is_platform_owner=true`.
3. Crear o identificar el usuario interno administrador.
4. Asociar ese usuario a Blackadia en `tbl_organization_users`.
5. Asignarle rol `SUPER_ADMIN`.

Si este seed inicial no existe, los endpoints de administracion global responderan `403 Platform membership required`.

Configuracion manual inicial de la empresa owner:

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

Configuracion manual inicial del super usuario:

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

Para desarrollo actual:

- Mantener `RATE_LIMIT_BACKEND=memory` si no se quiere depender de Redis local.
- Mantener `LOG_FORMAT=text` para lectura sencilla.
- Mantener `AUTO_CREATE_TABLES=true` mientras se trabaja localmente.

Antes de produccion:

- Rotar `SECRET_KEY`.
- Rotar password de PostgreSQL.
- Rotar credenciales SMTP.
- Configurar OAuth real de Google/Microsoft.
- Definir CORS final.
- Usar `AUTO_CREATE_TABLES=false`.
- Ejecutar Alembic como mecanismo oficial de migracion.
- Confirmar CI verde en GitHub.
- Ejecutar pruebas manuales en Swagger.

Mejoras futuras:

- Subir cobertura en `users/service.py`.
- Cubrir subida/eliminacion de foto de perfil.
- Programar limpieza periodica de tokens expirados.
- Agregar observabilidad externa.
- Parametrizar CORS por `.env`.
- Normalizar nombres heredados en espanol/ingles si se desea mayor consistencia.

## 19. Comandos utiles

Desarrollo local:

```powershell
uvicorn app.main:app --reload --port 8000
```

Docker:

```powershell
docker compose up --build
docker compose up -d --build
docker compose down
```

Pruebas:

```powershell
.\venv\Scripts\pytest.exe -q
.\venv\Scripts\pytest.exe --cov=app --cov-report=term-missing -q
```

Calidad:

```powershell
.\venv\Scripts\flake8.exe --jobs=1 app tests migrations
.\venv\Scripts\bandit.exe -r app -ll -f json -o bandit-report.json
```

Migraciones:

```powershell
.\venv\Scripts\alembic.exe current
.\venv\Scripts\alembic.exe history
.\venv\Scripts\alembic.exe upgrade head
```

Git:

```powershell
git status --short
git add .
git commit -m "complete backend technical documentation"
git push
```
