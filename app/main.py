from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, APIRouter

from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from sqlalchemy import text

from app.core.logging_config import setup_logging
from app.core.database import engine, Base
from app.core.settings import settings
from app.core.public_routes import PUBLIC_ROUTES, PUBLIC_PREFIXES

from app.core.middleware import (
    AuditMiddleware,
    RateLimitMiddleware,
    AuthMiddleware,  # 🔥 IMPORTANTE
)

from app.core.exception_handlers import (
    http_exception_handler,
    generic_exception_handler,
)


from app.modules.users.routes import router as users_router
from app.modules.notificaciones.routes import router as notifications_router
from app.modules.organizations.routes import router as organizations_router
from app.modules.organization_users.routes import router as org_users_router
from app.modules.auth.routes import router as auth_router

# 🔥 (si creaste config separado)
from app.modules.organizations.config.routes import router as org_config_router

# 🔥 logger primero
logger = setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application...")

    if settings.AUTO_CREATE_TABLES:
        Base.metadata.create_all(bind=engine)
        logger.info("Tables verified / created successfully")

    yield

    logger.info("Shutting down application...")


app = FastAPI(
    title="Plataforma Servicios",
    version="1.0.0",
    lifespan=lifespan
)


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        routes=app.routes,
    )

    components = openapi_schema.setdefault("components", {})
    security_schemes = components.setdefault("securitySchemes", {})
    security_schemes["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": (
            "Pega aqui el access_token del login. Swagger enviara: "
            "Authorization: Bearer <token>"
        ),
    }

    for path, path_config in openapi_schema.get("paths", {}).items():
        if any(path.startswith(prefix) for prefix in PUBLIC_PREFIXES):
            continue

        for method, operation in path_config.items():
            method_upper = method.upper()

            if method_upper not in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                continue

            if (method_upper, path) in PUBLIC_ROUTES:
                continue

            operation.setdefault("security", [{"BearerAuth": []}])

    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi

# ==============================
# 🌐 CORS (PRIMERO)
# ==============================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # dev
        "http://localhost:5173",  # vite
        "https://tu-frontend.com",  # prod
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==============================
# 🔥 MIDDLEWARES (ORDEN CLAVE)
# ==============================

app.add_middleware(RateLimitMiddleware)
app.add_middleware(AuthMiddleware)   # 👈 NUEVO
app.add_middleware(AuditMiddleware)

# ==============================
# ⚠️ EXCEPTIONS
# ==============================

app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# ==============================
# 🔗 ROUTES
# ==============================

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(users_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(organizations_router)
api_v1_router.include_router(org_users_router)
api_v1_router.include_router(auth_router)

# 🔥 config de organización (multi-tenant)
api_v1_router.include_router(org_config_router)

# 🔥 registrar rutas
app.include_router(api_v1_router)


# ==============================
# 🏠 ROOT
# ==============================

@app.get("/")
def home():
    logger.info("Home endpoint executed")
    return {"message": "Backend active 🚀"}


@app.get("/health", tags=["Health"])
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("HEALTH_DB_CHECK_FAILED | error=%s", str(exc))
        return {
            "status": "degraded",
            "database": "unavailable",
            "version": app.version,
        }

    return {
        "status": "ok",
        "database": "available",
        "version": app.version,
    }
