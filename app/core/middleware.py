import logging
import time
import uuid
from collections import defaultdict, deque

import jwt
from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.database import SessionLocal
from app.core.public_routes import PUBLIC_PREFIXES, PUBLIC_ROUTES
from app.core.settings import settings
from app.core.utils import get_client_ip
from app.modules.auditoria import service as audit_service

try:
    import redis
except ImportError:
    redis = None


logger = logging.getLogger("plataforma_servicios")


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
        self.redis_client = self._build_redis_client()

    def _build_redis_client(self):
        if settings.RATE_LIMIT_BACKEND.lower() != "redis":
            return None

        if not settings.REDIS_URL:
            logger.warning("RATE_LIMIT_REDIS_DISABLED | reason=missing_redis_url")
            return None

        if redis is None:
            logger.warning("RATE_LIMIT_REDIS_DISABLED | reason=redis_package_missing")
            return None

        try:
            client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            client.ping()
            logger.info("RATE_LIMIT_REDIS_ENABLED")
            return client
        except Exception as exc:
            logger.warning("RATE_LIMIT_REDIS_DISABLED | error=%s", str(exc))
            return None

    def _obtener_limite(self, method: str, path: str):
        exact = self.route_limits.get((method, path))

        if exact:
            return exact

        if method == "PUT" and path.startswith("/api/v1/users/"):
            return self.route_limits[("PUT", "/api/v1/users/")]

        if method == "DELETE" and path.startswith("/api/v1/users/"):
            return self.route_limits[("DELETE", "/api/v1/users/")]

        return self.default_limit

    def _is_request_allowed_in_memory(self, key, max_requests, window_seconds):
        now = time.time()
        request_queue = self.requests[key]

        while request_queue and now - request_queue[0] > window_seconds:
            request_queue.popleft()

        if len(request_queue) >= max_requests:
            return False

        request_queue.append(now)
        return True

    def _is_request_allowed_in_redis(self, key, max_requests, window_seconds):
        redis_key = f"rate_limit:{key}"

        try:
            current_count = self.redis_client.incr(redis_key)

            if current_count == 1:
                self.redis_client.expire(redis_key, window_seconds)

            return current_count <= max_requests
        except Exception as exc:
            logger.warning("RATE_LIMIT_REDIS_FALLBACK | error=%s", str(exc))
            self.redis_client = None
            return self._is_request_allowed_in_memory(
                key,
                max_requests,
                window_seconds,
            )

    async def dispatch(self, request: Request, call_next):
        ip_cliente = get_client_ip(request)
        method = request.method
        path = request.url.path

        max_requests, window_seconds = self._obtener_limite(method, path)
        key = f"{ip_cliente}:{method}:{path}"

        if self.redis_client:
            allowed = self._is_request_allowed_in_redis(
                key,
                max_requests,
                window_seconds,
            )
        else:
            allowed = self._is_request_allowed_in_memory(
                key,
                max_requests,
                window_seconds,
            )

        if not allowed:
            logger.warning(
                f"RATE_LIMIT_BLOCK | ip={ip_cliente} | method={method} | path={path}"
            )

            return JSONResponse(
                status_code=429,
                content={
                    "success": False,
                    "status_code": 429,
                    "message": (
                        "Demasiadas solicitudes. Intenta nuevamente "
                        "en unos segundos."
                    ),
                },
            )

        return await call_next(request)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        method = request.method

        if method == "OPTIONS":
            return await call_next(request)

        if (method, path) in PUBLIC_ROUTES:
            return await call_next(request)

        if any(path.startswith(p) for p in PUBLIC_PREFIXES):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Token requerido"},
            )

        token = auth_header.split(" ")[1]

        try:
            payload = jwt.decode(
                token,
                settings.SECRET_KEY,
                algorithms=["HS256"],
            )

            if payload.get("type") != "access":
                raise jwt.InvalidTokenError("Invalid token type")

            user_id = payload.get("sub")
            org_id = payload.get("org")

            if not user_id:
                raise jwt.InvalidTokenError("Invalid token payload")

            request.state.usuario_id = int(user_id)
            request.state.organization_id = org_id

        except jwt.ExpiredSignatureError:
            return JSONResponse(
                status_code=401,
                content={"detail": "Token expirado"},
            )

        except jwt.InvalidTokenError:
            return JSONResponse(
                status_code=401,
                content={"detail": "Token invalido"},
            )

        return await call_next(request)


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        inicio = time.perf_counter()

        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        ip_cliente = get_client_ip(request)

        try:
            response = await call_next(request)
            status_code = response.status_code

        except Exception as exc:
            status_code = 500

            logger.exception(
                f"{request.method} {request.url.path} | "
                f"status=500 | request_id={request_id} | "
                f"ip={ip_cliente} | error={str(exc)}"
            )

            db = SessionLocal()

            try:
                audit_service.registrar_auditoria(
                    db,
                    modulo="api",
                    accion=f"{request.method} {request.url.path}",
                    entidad_id=None,
                    usuario_id=None,
                    detalle=f"ERROR: {str(exc)}",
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
