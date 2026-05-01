from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from sqlalchemy import text

from app.core.database import Base, engine
from app.core.exception_handlers import (
    generic_exception_handler,
    http_exception_handler,
)
from app.core.logging_config import setup_logging
from app.core.middleware import (
    AuditMiddleware,
    AuthMiddleware,
    RateLimitMiddleware,
)
from app.core.public_routes import PUBLIC_PREFIXES, PUBLIC_ROUTES
from app.core.settings import settings
from app.modules.auth.routes import router as auth_router
from app.modules.ai_recognition.routes import router as ai_recognition_router
from app.modules.memory.routes import router as memory_router
from app.modules.notificaciones.routes import router as notifications_router
from app.modules.organization_users.routes import router as org_users_router
from app.modules.organizations.config.routes import router as org_config_router
from app.modules.organizations.routes import router as organizations_router
from app.modules.users.routes import router as users_router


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
    lifespan=lifespan,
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

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:9003",
        "https://tu-frontend.com",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(RateLimitMiddleware)
app.add_middleware(AuthMiddleware)
app.add_middleware(AuditMiddleware)

app.add_exception_handler(HTTPException, http_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(users_router)
api_v1_router.include_router(ai_recognition_router)
api_v1_router.include_router(memory_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(organizations_router)
api_v1_router.include_router(org_users_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(org_config_router)

app.include_router(api_v1_router)


@app.get("/")
def home():
    logger.info("Home endpoint executed")
    return {"message": "Backend active"}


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
