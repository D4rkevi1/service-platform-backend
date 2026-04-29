import hashlib
import secrets
from datetime import UTC, datetime, timedelta

import jwt

from app.core.settings import settings
from app.core.utils import now_colombia
from app.modules.token import repository as token_repository


REFRESH_TOKEN_TYPE = "REFRESH_TOKEN"


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _create_persistent_token(db, user_id: int, token_type: str):
    raw_token = secrets.token_urlsafe(48)
    expires_at = now_colombia() + timedelta(days=7)

    token_repository.guardar(
        db,
        {
            "usuario_id": user_id,
            "tipo": token_type,
            "token": hash_token(raw_token),
            "fecha_expiracion": expires_at,
        },
    )

    return raw_token, expires_at


def create_refresh_token(db, user_id: int):
    return _create_persistent_token(db, user_id, REFRESH_TOKEN_TYPE)


def create_jwt_access_token(user_id: int, organization_id: int | None):
    issued_at = datetime.now(UTC)
    expire = issued_at + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "org": organization_id,
        "exp": expire,
        "iat": issued_at,
        "type": "access",
        "iss": "plataforma-servicios",
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm="HS256",
    )

    return token, expire
