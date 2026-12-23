import hashlib

from fastapi import Request
from datetime import datetime, date
from zoneinfo import ZoneInfo

from app.core.settings import settings


def now_colombia():
    return datetime.now(ZoneInfo("America/Bogota"))


def get_client_ip(request: Request) -> str | None:
    """
    IP del cliente. X-Forwarded-For lo puede escribir cualquiera, asi que solo
    se usa la entrada agregada por nuestros proxies (TRUSTED_PROXY_COUNT).
    """

    hops = settings.TRUSTED_PROXY_COUNT

    if hops > 0:
        forwarded = request.headers.get("x-forwarded-for", "")
        chain = [ip.strip() for ip in forwarded.split(",") if ip.strip()]

        if len(chain) >= hops:
            return chain[-hops]

    if request.client:
        return request.client.host

    return None


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def obtener_ip_cliente(request: Request) -> str | None:
    return get_client_ip(request)


def serializar_json(data: dict | None):
    if not data:
        return data

    resultado = {}

    for key, value in data.items():
        if isinstance(value, (date, datetime)):
            resultado[key] = value.isoformat()
        else:
            resultado[key] = value

    return resultado
