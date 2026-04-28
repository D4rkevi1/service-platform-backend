import time
import uuid
import logging
import jwt

from fastapi import Request
from collections import defaultdict, deque
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.public_routes import PUBLIC_ROUTES, PUBLIC_PREFIXES
from app.core.settings import settings
from app.core.database import SessionLocal
from app.core.utils import get_client_ip
from app.modules.auditoria import service as audit_service

logger = logging.getLogger("plataforma_servicios")


# ==============================
# 🚦 RATE LIMIT
# ==============================

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)

        self.requests = defaultdict(deque)

        self.route_limits = {
            ("POST", "/api/v1/auth/login"): (5, 60),
            ("POST", "/api/v1/auth/refresh"): (10, 60),
            ("POST", "/api/v1/users/forgot-password"): (5, 60),
            ("POST", "/api/v1/users/reset-password"): (5, 60),
            ("POST", "/api/v1/users/resend-verification"): (5, 60),
            ("POST", "/api/v1/users/"): (10, 60),
            ("PUT", "/api/v1/users/"): (20, 60),
            ("DELETE", "/api/v1/users/"): (10, 60),
        }

        self.default_limit = (60, 60)

    def _obtener_limite(self, method: str, path: str):
        exact = self.route_limits.get((method, path))

        if exact:
            return exact

        if method == "PUT" and path.startswith("/api/v1/users/"):
            return self.route_limits[("PUT", "/api/v1/users/")]

        if method == "DELETE" and path.startswith("/api/v1/users/"):
            return self.route_limits[("DELETE", "/api/v1/users/")]

        return self.default_limit

    async def dispatch(self, request: Request, call_next):
        ip_cliente = get_client_ip(request)

        method = request.method
        path = request.url.path

        max_requests, window_seconds = self._obtener_limite(method, path)

        key = f"{ip_cliente}:{method}:{path}"

        now = time.time()
        request_queue = self.requests[key]

        while request_queue and now - request_queue[0] > window_seconds:
            request_queue.popleft()

        if len(request_queue) >= max_requests:
            logger.warning(
                f"RATE_LIMIT_BLOCK | ip={ip_cliente} | method={method} | path={path}"
            )

            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "status_code": 429,
                    "message": "Demasiadas solicitudes. Intenta nuevamente en unos segundos.",
                },
            )

        request_queue.append(now)

        return await call_next(request)


# ==============================
# 🔐 AUTH (JWT)
# ==============================

class AuthMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request: Request, call_next):

        path = request.url.path
        method = request.method

        # ==============================
        # 🔓 RUTAS PÚBLICAS
        # ==============================

        # exact match (más seguro)
        if (method, path) in PUBLIC_ROUTES:
            return await call_next(request)

        # prefix match (docs, swagger)
        if any(path.startswith(p) for p in PUBLIC_PREFIXES):
            return await call_next(request)

        # ==============================
        # 🔐 VALIDACIÓN TOKEN
        # ==============================

        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Token requerido"}
            )

        token = auth_header.split(" ")[1]

        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=["HS256"]
            )

            # 🔥 validar tipo de token
            if payload.get("type") != "access":
                raise jwt.InvalidTokenError("Invalid token type")

            user_id = payload.get("sub")
            org_id = payload.get("org")  # 🔥 multi-tenant

            if not user_id:
                raise jwt.InvalidTokenError("Invalid token payload")

            # 🔥 inyectar contexto
            request.state.usuario_id = int(user_id)
            request.state.organization_id = org_id  # puede ser None

        except jwt.ExpiredSignatureError:
            return JSONResponse(
                status_code=401,
                content={"detail": "Token expirado"}
            )

        except jwt.InvalidTokenError:
            return JSONResponse(
                status_code=401,
                content={"detail": "Token inválido"}
            )

        return await call_next(request)

# ==============================
# 🧾 AUDITORÍA
# ==============================


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        inicio = time.perf_counter()

        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        ip_cliente = get_client_ip(request)

        try:
            response = await call_next(request)
            status_code = response.status_code

        except Exception as e:
            status_code = 500

            logger.exception(
                f"{request.method} {request.url.path} | "
                f"status=500 | request_id={request_id} | "
                f"ip={ip_cliente} | error={str(e)}"
            )

            db = SessionLocal()

            try:
                audit_service.registrar_auditoria(
                    db,
                    modulo="api",
                    accion=f"{request.method} {request.url.path}",
                    entidad_id=None,
                    usuario_id=None,
                    detalle=f"ERROR: {str(e)}",
                    ip_address=ip_cliente,
                    request_id=request_id,
                )
            finally:
                db.close()

            raise

        usuario_id = getattr(request.state, "usuario_id", None)

        duracion_ms = round((time.perf_counter() - inicio) * 1000, 2)

        logger.info(
            f"{request.method} {request.url.path} | "
            f"status={status_code} | duration_ms={duracion_ms} | "
            f"request_id={request_id} | ip={ip_cliente}"
        )

        db = SessionLocal()

        try:
            audit_service.registrar_auditoria(
                db,
                modulo="api",
                accion=f"{request.method} {request.url.path}",
                entidad_id=None,
                usuario_id=usuario_id,
                detalle=(
                    f"status={status_code} | "
                    f"duration_ms={duracion_ms} | "
                    f"request_id={request_id}"
                ),
                ip_address=ip_cliente,
                request_id=request_id,
            )
        finally:
            db.close()

        response.headers["X-Request-ID"] = request_id

        return response
